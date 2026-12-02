// Fixed, offline actors for process telemetry. Each accepts only its declared fixture inputs.
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Security.AccessControl;
using System.Threading;
using Microsoft.Win32;

class CommandActor {
    const string Root = @"C:\lab\fixtures\command-actors";
    const string LocalFile = Root + @"\share\marker.txt";
    const string SharedFile = @"\\localhost\TelemetryLabMarkers\marker.txt";
    const string Package = "https://example.invalid/fixture.msi";
    static int Main(string[] args) {
        string name = Path.GetFileNameWithoutExtension(typeof(CommandActor).Assembly.Location).ToLowerInvariant();
        if ((name == "calc" || name == "telemetrycalculator") && args.Length == 0) {
            Thread.Sleep(2000);
            return 0;
        }
        if (name == "rundll32") {
            if (args.Length == 2 && args[0] == "--escaped-path" &&
                (args[1] == SharedFile.Replace(@"\", @"\\") || args[1] == LocalFile.Replace(@"\", @"\\"))) {
                Console.Write(File.ReadAllText(args[1].Replace(@"\\", @"\")));
                return 0;
            }
            if (args.SequenceEqual(new[]{"Execute","RegRead","window.close"}) ||
                args.SequenceEqual(new[]{"Execute","ReadValue","window.close"})) {
                string value = Registry.GetValue(@"HKEY_LOCAL_MACHINE\SOFTWARE\TelemetryLab\CommandActor", "Marker", null) as string;
                if (value == null) return 1;
                Console.Write(value);
                return 0;
            }
        }
        if (name == "sc" && args.Length == 3 && args[0] == "sdset" && args[1] == "TelemetryMock" &&
            (args[2] == "D:(D;;RP;;;IU)" || args[2] == "D:(A;;RP;;;IU)")) {
            var sd = new RawSecurityDescriptor(args[2]);
            var data = new byte[sd.BinaryLength];
            sd.GetBinaryForm(data, 0);
            using (var record = new FileStream("mock-service.sd", FileMode.CreateNew)) {
                record.Write(data, 0, data.Length);
            }
            Console.Write(sd.DiscretionaryAcl[0].AceType);
            return 0;
        }
        if (name == "cmd" && args.Length == 2 && args[0] == "/r" &&
            (args[1] == "package.usb" || args[1] == "package.txt")) {
            if (File.ReadAllText(Path.Combine(Root, args[1])) != Package) return 1;
            var child = new ProcessStartInfo(Path.Combine(Root, "msiexec.exe"), "/q " + Package);
            child.UseShellExecute = false;
            using (var process = Process.Start(child)) {
                process.WaitForExit();
                return process.ExitCode;
            }
        }
        if (name == "msiexec" && args.SequenceEqual(new[]{"/q", Package})) {
            // The package manifest resolves to a local text marker in this fixture.
            Console.Write(File.ReadAllText(LocalFile));
            return 0;
        }
        return 2;
    }
}
