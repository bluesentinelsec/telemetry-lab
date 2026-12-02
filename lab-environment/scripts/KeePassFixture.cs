using System;

// Identity-only lab fixture for the selected KeePass target-image predicate.
internal static class KeePassFixture
{
    internal static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--identity")
        {
            Console.WriteLine("telemetry-lab-inert-target");
            return 0;
        }
        if (args.Length != 0) return 2;
        Console.WriteLine("ready");
        Console.ReadLine();
        return 0;
    }
}
