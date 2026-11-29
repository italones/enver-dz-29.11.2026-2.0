using CaesarChat.Core;
using CaesarChat.Net;

Console.Write("Порт (5000): ");
var portText = Console.ReadLine();
var port = int.TryParse(portText, out var p) ? p : 5000;

using var log = new FileLog("server.log");
var server = new CaesarServer(port, log);

var thread = new Thread(server.Start) { IsBackground = true };
thread.Start();

Console.WriteLine("Команда: stop");
while (true)
{
    var line = Console.ReadLine();
    if (line is null) break;
    if (line.Equals("stop", StringComparison.OrdinalIgnoreCase))
    {
        server.Stop();
        break;
    }
}