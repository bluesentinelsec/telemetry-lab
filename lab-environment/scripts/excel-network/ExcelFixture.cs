using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.RegularExpressions;

// One lab-owned Office-named actor for all four measured language parents.
internal static class ExcelFixture
{
    internal static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--identity")
        {
            Console.WriteLine("telemetry-lab-excel-network-fixture");
            return 0;
        }
        if (args.Length != 1 || !Regex.IsMatch(args[0], @"\A[0-9a-f]{24}\z")) return 2;
        var address = IPAddress.Parse(File.ReadAllText(@"C:\lab\fixtures\uncommon-port.txt").Trim());
        if (address.AddressFamily != AddressFamily.InterNetwork) return 2;
        var message = Encoding.ASCII.GetBytes(args[0]);
        using (var client = new TcpClient(AddressFamily.InterNetwork))
        {
            client.ReceiveTimeout = 5000;
            client.SendTimeout = 5000;
            var connect = client.ConnectAsync(address, 8080);
            if (!connect.Wait(5000)) return 1;
            using (var stream = client.GetStream())
            {
                stream.Write(message, 0, message.Length);
                var reply = new byte[message.Length];
                int used = 0;
                while (used < reply.Length)
                {
                    int count = stream.Read(reply, used, reply.Length - used);
                    if (count == 0) return 1;
                    used += count;
                }
                Console.WriteLine(Encoding.ASCII.GetString(reply));
            }
        }
        return 0;
    }
}
