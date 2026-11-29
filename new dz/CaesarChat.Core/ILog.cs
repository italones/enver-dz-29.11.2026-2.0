namespace CaesarChat.Core;

public interface ILog
{
    void Write(string message);
}

public sealed class ConsoleLog : ILog
{
    public void Write(string message) =>
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] {message}");
}

public sealed class FileLog : ILog, IDisposable
{
    private readonly StreamWriter _writer;
    private readonly object _lock = new();

    public FileLog(string path)
    {
        _writer = new StreamWriter(path, append: true) { AutoFlush = true };
    }

    public void Write(string message)
    {
        lock (_lock) _writer.WriteLine($"[{DateTime.Now:O}] {message}");
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] {message}");
    }

    public void Dispose() => _writer.Dispose();
}