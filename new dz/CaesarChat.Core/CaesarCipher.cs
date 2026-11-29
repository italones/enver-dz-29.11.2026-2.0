namespace CaesarChat.Core;

public static class CaesarCipher
{
    public static string Encrypt(string text, int shift)
    {
        if (string.IsNullOrEmpty(text)) return text;

        shift = ((shift % 26) + 26) % 26;
        var chars = text.ToCharArray();

        for (int i = 0; i < chars.Length; i++)
        {
            char c = chars[i];
            if (c >= 'A' && c <= 'Z')
                chars[i] = (char)('A' + (c - 'A' + shift) % 26);
            else if (c >= 'a' && c <= 'z')
                chars[i] = (char)('a' + (c - 'a' + shift) % 26);
        }
        return new string(chars);
    }

    public static string Decrypt(string text, int shift) => Encrypt(text, -shift);
}