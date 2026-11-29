using CaesarChat.Net;

Console.Write("Host (127.0.0.1): ");
var host = Console.ReadLine();
if (string.IsNullOrWhiteSpace(host)) host = "127.0.0.1";

Console.Write("Port (5000): ");
var portText = Console.ReadLine();
var port = int.TryParse(portText, out var p) ? p : 5000;

using var client = new CaesarClient();
try
{
    client.Connect(host!, port);
}
catch (Exception ex)
{
    Console.WriteLine($"Не удалось подключиться: {ex.Message}");
    return;
}

Console.WriteLine("Подключено.");
Console.WriteLine("Команды:");
Console.WriteLine("  shift <n>        — задать сдвиг");
Console.WriteLine("  encrypt <text>   — зашифровать текст");
Console.WriteLine("  quit             — выход");

while (true)
{
    Console.Write("> ");
    var line = Console.ReadLine();
    if (line is null) break;
    if (line.Trim().Length == 0) continue;

    var reply = client.Send(line);
    if (reply is null)
    {
        Console.WriteLine("[соединение закрыто]");
        break;
    }
    Console.WriteLine(reply);

    if (line.Equals("quit", StringComparison.OrdinalIgnoreCase))
        break;
}