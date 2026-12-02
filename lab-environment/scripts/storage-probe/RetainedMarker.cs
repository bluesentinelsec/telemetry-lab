using System;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

// Release one redundant directory entry of a permanent, hash-checked lab fixture.
class RetainedMarker {
    const string Backing = @"C:\lab\study-probes\RetainedMarker.exe";
    const string Marker = @"C:\lab\study-probes\DailyMarker.exe";

    [StructLayout(LayoutKind.Sequential)]
    struct Identity {
        public uint Attributes;
        public System.Runtime.InteropServices.ComTypes.FILETIME Created, Accessed, Written;
        public uint Volume, SizeHigh, SizeLow, Links, IndexHigh, IndexLow;
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetFileInformationByHandle(SafeFileHandle handle, out Identity info);

    static Identity Inspect(string path) {
        using (var file = File.Open(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)) {
            Identity result;
            if (!GetFileInformationByHandle(file.SafeFileHandle, out result))
                throw new IOException("Cannot establish fixture identity");
            return result;
        }
    }

    static int Main(string[] args) {
        if (args.Length != 0) return 2;
        var retained = Inspect(Backing);
        var marker = Inspect(Marker);
        if (retained.Links != 2 || marker.Links != 2 || retained.Volume != marker.Volume ||
            retained.IndexHigh != marker.IndexHigh || retained.IndexLow != marker.IndexLow ||
            (File.GetAttributes(Marker) & FileAttributes.ReparsePoint) != 0) return 1;
        File.Delete(Marker);
        return File.Exists(Backing) && !File.Exists(Marker) ? 0 : 1;
    }
}
