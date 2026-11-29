using System.Net.Sockets;
using System.Text;

namespace CaesarChat.Net;

public sealed class CaesarClient : IDisposable
{
    private TcpClient? _client;
    private StreamReader? _reader;
    private StreamWriter? _writer;

    public void Connect(string host, int port)
    {
        _client = new TcpClient();
        _client.Connect(host, port);
        var stream = _client.GetStream();
        _reader = new StreamReader(stream, new UTF8Encoding(false));
        _writer = new StreamWriter(stream, new UTF8Encoding(false)) { AutoFlush = true, NewLine = "\n" };
    }

    public string? Send(string line)
    {
        if (_writer is null || _reader is null)
            throw new InvalidOperationException("Не подключено");

        _writer.WriteLine(line);
        return _reader.ReadLine();
    }

    public void Dispose()
    {
        try { _writer?.WriteLine("QUIT"); } catch { }
        _reader?.Dispose();
        _writer?.Dispose();
        _client?.Close();
    }
}