using System;
using System.Diagnostics;
using System.IO;

// The fixture owns one child process. stdout is inherited by the measured launcher.
internal static class DefaultPackFixture
{
    internal static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--identity")
        {
            Console.WriteLine("telemetry-lab-defaultpack-parent");
            return 0;
        }
        if (args.Length != 0) return 2;
        var info = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "hostname.exe"));
        info.UseShellExecute = false;
        using (var child = Process.Start(info))
        {
            child.WaitForExit();
            return child.ExitCode;
        }
    }
}
