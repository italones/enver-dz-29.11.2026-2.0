// CurrencyServer.cs — простая версия "как пишет новичок"
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace CurrencyExchange
{
    // Простой класс для хранения пользователей
    public class Users
    {
        // логин -> пароль (в открытом виде, как делают новички; в реальности так нельзя!)
        public Dictionary<string, string> All = new Dictionary<string, string>();

        public Users()
        {
            All["admin"] = "admin";
        }

        public bool Check(string login, string password)
        {
            if (!All.ContainsKey(login)) return false;
            return All[login] == password;
        }

        public bool Add(string login, string password)
        {
            if (All.ContainsKey(login)) return false;
            All[login] = password;
            return true;
        }
    }

    // Простой класс для курсов
    public class Rates
    {
        // сколько единиц валюты за 1 USD
        public Dictionary<string, double> PerUsd = new Dictionary<string, double>();

        public Rates()
        {
            PerUsd["USD"] = 1;
            PerUsd["EUR"] = 0.92;
            PerUsd["GBP"] = 0.79;
            PerUsd["RUB"] = 92.5;
            PerUsd["JPY"] = 150;
            PerUsd["CNY"] = 7.2;
        }

        public bool TryGet(string from, string to, out double rate)
        {
            rate = 0;
            from = from.ToUpper();
            to = to.ToUpper();
            if (!PerUsd.ContainsKey(from)) return false;
            if (!PerUsd.ContainsKey(to)) return false;
            rate = PerUsd[to] / PerUsd[from];
            return true;
        }
    }

    // Простая "память" о клиенте: сколько запросов сделал и до какого времени заблокирован
    public class LimitInfo
    {
        public int Requests;
        public DateTime BlockedUntil = DateTime.MinValue;
    }

    public class CurrencyServer
    {
        // настройки
        public int Port = 5000;
        public int MaxClients = 10;
        public int MaxRequests = 5;
        public int BlockSeconds = 60;

        private Rates rates = new Rates();
        private Users users = new Users();

        // сколько сейчас клиентов
        private int currentClients = 0;

        // лимиты по логину
        private Dictionary<string, LimitInfo> limits = new Dictionary<string, LimitInfo>();

        // лог в файл
        private string logFile = "connections.log";
        private object logLock = new object();

        private TcpListener listener;
        private bool working = true;

        // ---------- ЛОГ ----------
        private void Log(string text)
        {
            lock (logLock)
            {
                File.AppendAllText(logFile, DateTime.Now + " " + text + Environment.NewLine);
            }
            Console.WriteLine("[LOG] " + text);
        }

        // ---------- ЗАПУСК ----------
        public void Start()
        {
            // спросим настройки у пользователя
            Console.Write("Порт (5000): ");
            string p = Console.ReadLine();
            if (p != "") Port = int.Parse(p);

            Console.Write("Макс. клиентов (10): ");
            string m = Console.ReadLine();
            if (m != "") MaxClients = int.Parse(m);

            Console.Write("Макс. запросов на сессию (5): ");
            string r = Console.ReadLine();
            if (r != "") MaxRequests = int.Parse(r);

            listener = new TcpListener(IPAddress.Any, Port);
            listener.Start();
            Console.WriteLine("Сервер запущен на порту " + Port);

            // запускаем отдельный поток для приёма клиентов
            Task.Run(AcceptLoop);

            // основной поток — команды сервера
            while (working)
            {
                string line = Console.ReadLine();
                if (line == null) break;
                if (line == "quit") break;

                if (line.StartsWith("adduser "))
                {
                    string[] parts = line.Split(' ');
                    if (parts.Length == 3)
                    {
                        if (users.Add(parts[1], parts[2]))
                            Console.WriteLine("Пользователь добавлен");
                        else
                            Console.WriteLine("Такой логин уже есть");
                    }
                    else
                    {
                        Console.WriteLine("Формат: adduser логин пароль");
                    }
                }
                else if (line == "users")
                {
                    foreach (string login in users.All.Keys)
                        Console.WriteLine(login);
                }
                else if (line == "settings")
                {
                    Console.WriteLine("Порт=" + Port + " МаксКлиентов=" + MaxClients +
                                      " МаксЗапросов=" + MaxRequests +
                                      " СейчасКлиентов=" + currentClients);
                }
            }

            working = false;
            listener.Stop();
            Console.WriteLine("Сервер остановлен");
        }

        // ---------- ПРИЁМ КЛИЕНТОВ ----------
        private async Task AcceptLoop()
        {
            while (working)
            {
                TcpClient client;
                try
                {
                    client = await listener.AcceptTcpClientAsync();
                }
                catch
                {
                    break; // listener.Stop()
                }

                // ЗАДАНИЕ 3: проверка максимума клиентов
                if (currentClients >= MaxClients)
                {
                    // отказываем
                    try
                    {
                        NetworkStream s = client.GetStream();
                        StreamWriter w = new StreamWriter(s, new UTF8Encoding(false));
                        w.NewLine = "\n";
                        w.AutoFlush = true;
                        w.WriteLine("ERR SERVER_BUSY server under load, try later");
                        w.Close();
                        client.Close();
                        Log("Отказ: сервер перегружен");
                    }
                    catch { }
                    continue;
                }

                // увеличиваем счётчик
                currentClients = currentClients + 1;

                // обрабатываем клиента в отдельной задаче
                Task.Run(() => HandleClient(client));
            }
        }

        // ---------- ОБРАБОТКА ОДНОГО КЛИЕНТА ----------
        private async Task HandleClient(TcpClient client)
        {
            string endpoint = client.Client.RemoteEndPoint.ToString();
            string login = null;
            bool normalExit = false;

            try
            {
                NetworkStream stream = client.GetStream();
                StreamReader reader = new StreamReader(stream, new UTF8Encoding(false));
                StreamWriter writer = new StreamWriter(stream, new UTF8Encoding(false));
                writer.NewLine = "\n";
                writer.AutoFlush = true;

                // ЗАДАНИЕ 4: первая строка должна быть AUTH
                string first = await reader.ReadLineAsync();
                if (first == null)
                {
                    client.Close();
                    return;
                }

                string[] auth = first.Split(' ');
                if (auth.Length != 3 || auth[0] != "AUTH")
                {
                    writer.WriteLine("ERR AUTH_FAILED use: AUTH login password");
                    client.Close();
                    return;
                }

                login = auth[1];
                string password = auth[2];

                if (!users.Check(login, password))
                {
                    writer.WriteLine("ERR AUTH_FAILED");
                    Log("Неудачный вход: " + login + " (" + endpoint + ")");
                    client.Close();
                    return;
                }

                Log("Подключился: " + login + " (" + endpoint + ")");
                writer.WriteLine("AUTH_OK");

                // ЗАДАНИЕ 2: цикл запросов
                while (true)
                {
                    string line = await reader.ReadLineAsync();
                    if (line == null) break;

                    if (line.ToUpper() == "QUIT")
                    {
                        writer.WriteLine("BYE");
                        normalExit = true;
                        break;
                    }

                    string[] parts = line.Split(' ');
                    if (parts.Length != 2)
                    {
                        writer.WriteLine("ERR format: FROM TO");
                        continue;
                    }

                    // получаем состояние лимита для логина
                    if (!limits.ContainsKey(login))
                        limits[login] = new LimitInfo();

                    LimitInfo info = limits[login];

                    // если заблокирован — проверяем, не истекло ли время
                    if (info.BlockedUntil > DateTime.Now)
                    {
                        int secondsLeft = (int)Math.Ceiling((info.BlockedUntil - DateTime.Now).TotalSeconds);
                        writer.WriteLine("ERR LIMIT_REACHED " + secondsLeft);
                        Log("Лимит: " + login + " заблокирован ещё на " + secondsLeft + " сек");
                        break; // рвём соединение
                    }

                    // если время истекло — сбрасываем
                    if (info.BlockedUntil != DateTime.MinValue && info.BlockedUntil <= DateTime.Now)
                    {
                        info.Requests = 0;
                        info.BlockedUntil = DateTime.MinValue;
                    }

                    // проверяем, не исчерпан ли лимит
                    if (info.Requests >= MaxRequests)
                    {
                        info.BlockedUntil = DateTime.Now.AddSeconds(BlockSeconds);
                        writer.WriteLine("ERR LIMIT_REACHED " + BlockSeconds);
                        Log("Лимит: " + login + " исчерпал " + MaxRequests + " запросов");
                        break; // рвём соединение
                    }

                    // выполняем запрос
                    info.Requests = info.Requests + 1;

                    string from = parts[0];
                    string to = parts[1];
                    double rate;

                    if (rates.TryGet(from, to, out rate))
                    {
                        string answer = rate.ToString("0.######");
                        writer.WriteLine(answer);
                        Log("Запрос " + login + ": " + from + "->" + to + " = " + answer);
                    }
                    else
                    {
                        writer.WriteLine("ERR unknown currency");
                        Log("Запрос " + login + ": " + from + "->" + to + " = ERR");
                    }

                    // если это был последний разрешённый запрос
                    if (info.Requests >= MaxRequests)
                    {
                        info.BlockedUntil = DateTime.Now.AddSeconds(BlockSeconds);
                        writer.WriteLine("ERR LIMIT_REACHED " + BlockSeconds);
                        Log("Лимит: " + login + " исчерпал " + MaxRequests + " запросов");
                        break;
                    }
                }

                writer.Close();
                reader.Close();
                stream.Close();
            }
            catch (Exception ex)
            {
                Log("Ошибка у клиента " + endpoint + ": " + ex.Message);
            }
            finally
            {
                // ЗАДАНИЕ 3: уменьшаем счётчик
                currentClients = currentClients - 1;

                string who = login == null ? endpoint : login + " (" + endpoint + ")";
                if (normalExit)
                    Log("Отключился: " + who);
                else
                    Log("Отключился (разрыв): " + who);

                client.Close();
            }
        }
    }

    // Точка входа
    class Program
    {
        static void Main()
        {
            CurrencyServer server = new CurrencyServer();
            server.Start();
        }
    }
}