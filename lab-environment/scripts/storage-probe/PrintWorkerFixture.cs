using System;
using System.Diagnostics;
using System.IO;
using System.Threading;

// The CDK-owned mock print worker acknowledges readiness and an ordinary close.
internal static class PrintWorkerFixture
{
    internal static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--identity")
        {
            Console.WriteLine("telemetry-lab-inert-print-worker");
            return 0;
        }
        if (args.Length != 1 || args[0] != "--worker-session") return 2;
        File.WriteAllText("ready", Process.GetCurrentProcess().Id.ToString());
        for (int i = 0; i < 750; ++i)
        {
            if (File.Exists("finish"))
            {
                File.WriteAllText("result", "normal-exit");
                return 0;
            }
            Thread.Sleep(20);
        }
        return 3;
    }
}
