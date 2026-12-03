using System;
using System.Diagnostics;
using System.IO;
using System.Threading;

// Lab-owned console fixture for the selected target-image predicate.
internal static class KeePassFixture
{
    private static int WaitForShutdown()
    {
        using (var interrupted = new ManualResetEvent(false))
        {
            Console.CancelKeyPress += delegate(object sender, ConsoleCancelEventArgs e)
            {
                if (e.SpecialKey == ConsoleSpecialKey.ControlBreak)
                {
                    e.Cancel = true;
                    interrupted.Set();
                }
            };
            File.WriteAllText("ready", Process.GetCurrentProcess().Id.ToString());
            for (int i = 0; i < 150; ++i)
            {
                if (interrupted.WaitOne(100))
                {
                    File.WriteAllText("result", "console-break");
                    return 0;
                }
                if (File.Exists("finish"))
                {
                    File.WriteAllText("result", "normal-exit");
                    return 0;
                }
            }
        }
        return 3;
    }

    internal static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--identity")
        {
            Console.WriteLine("telemetry-lab-inert-target");
            return 0;
        }
        if (args.Length == 1 && args[0] == "--console-shutdown") return WaitForShutdown();
        if (args.Length != 0) return 2;
        Console.WriteLine("ready");
        Console.ReadLine();
        return 0;
    }
}
