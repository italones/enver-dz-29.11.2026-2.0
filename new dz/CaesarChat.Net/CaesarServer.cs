using System.Net;
using System.Net.Sockets;
using System.Text;
using CaesarChat.Core;

namespace CaesarChat.Net;

public sealed class CaesarServer
{
    private readonly int _port;
    private readonly ILog _log;
    private readonly TcpListener _listener;
    private bool _working = true;

    public CaesarServer(int port, ILog log)
    {
        _port = port;
        _log = log;
        _listener = new TcpListener(IPAddress.Any, port);
    }

    public void Start()
    {
        _listener.Start();
        _log.Write($"Сервер запущен на порту {_port}");

        while (_working)
        {
            TcpClient client;
            try { client = _listener.AcceptTcpClient(); }
            catch { break; }

            var ep = client.Client.RemoteEndPoint?.ToString() ?? "?";
            _log.Write($"Подключился клиент {ep}");

            var t = new Thread(() => HandleClient(client, ep));
            t.IsBackground = true;
            t.Start();
        }
    }

    public void Stop()
    {
        _working = false;
        _listener.Stop();
        _log.Write("Сервер остановлен");
    }

    private void HandleClient(TcpClient client, string endpoint)
    {
        int shift = 3;

        try
        {
            using (client)
            using (var stream = client.GetStream())
            using (var reader = new StreamReader(stream, new UTF8Encoding(false)))
            using (var writer = new StreamWriter(stream, new UTF8Encoding(false)) { AutoFlush = true, NewLine = "\n" })
            {
                while (true)
                {
                    var line = reader.ReadLine();
                    if (line is null) break;

                    _log.Write($"Получено от {endpoint}: \"{line}\"");

                    var parts = line.Split(' ', 2, StringSplitOptions.None);
                    var cmd = parts[0].ToUpperInvariant();
                    var arg = parts.Length > 1 ? parts[1] : "";

                    switch (cmd)
                    {
                        case "QUIT":
                            writer.WriteLine(Protocol.Bye);
                            _log.Write($"Клиент {endpoint} отключился по QUIT");
                            return;

                        case "SHIFT":
                            if (!int.TryParse(arg, out var newShift))
                            {
                                writer.WriteLine($"{Protocol.Err} shift must be integer");
                                break;
                            }
                            shift = ((newShift % 26) + 26) % 26;
                            writer.WriteLine($"{Protocol.Ok} SHIFT {shift}");
                            _log.Write($"Сдвиг для {endpoint} = {shift}");
                            break;

                        case "ENCRYPT":
                            if (arg.Length == 0)
                            {
                                writer.WriteLine($"{Protocol.Err} empty text");
                                break;
                            }
                            var cipher = CaesarCipher.Encrypt(arg, shift);
                            writer.WriteLine($"{Protocol.Ok} {cipher}");
                            _log.Write($"Зашифровано для {endpoint} (shift={shift}): \"{arg}\" -> \"{cipher}\"");
                            break;

                        default:
                            writer.WriteLine($"{Protocol.Err} unknown command");
                            break;
                    }
                }
            }
        }
        catch (Exception ex)
        {
            _log.Write($"Ошибка у {endpoint}: {ex.Message}");
        }
        finally
        {
            _log.Write($"Клиент {endpoint} отключён");
        }
    }
}