/*
 * TTP composite: unc_actor
 *
 * Rule under test
 *   Name:     Rundll32 UNC Path Execution
 *   Rule ID:  7c2fc809-0fe9-8c6c-f4fe-a91dbe65ad8d
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 where the image ends in \rundll32.exe (or
 *             OriginalFileName is RUNDLL32.EXE, or the command line contains
 *             rundll32) and the command line contains a UNC-style prefix (a
 *             space followed by backslashes), excluding \\.\pipe paths.
 *
 * Behavior
 *   1. Start C:\lab\fixtures\command-actors\rundll32.exe with the command-line
 *      arguments --escaped-path \\\\localhost\TelemetryLabMarkers\marker.txt
 *      (an escaped UNC path).
 *   2. The rundll32 fixture decodes the path and reads marker.txt from the
 *      \\localhost\TelemetryLabMarkers SMB share.
 *
 * Remarks
 *   rundll32.exe is a lab mock; the harness provisions the loopback SMB share
 *   \\localhost\TelemetryLabMarkers with the marker.
 */

#include <process.h>
#include <wchar.h>
#include <iostream>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        std::cout << "unc_actor\n";
        return 0;
    }
    if (argc != 4) return 2;
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    const wchar_t *actor = L"C:\\lab\\fixtures\\command-actors\\rundll32.exe";
    return _wspawnl(_P_WAIT, actor, actor, L"--escaped-path", (active ? L"\\\\\\\\localhost\\\\TelemetryLabMarkers\\\\marker.txt" : L"C:\\\\lab\\\\fixtures\\\\command-actors\\\\share\\\\marker.txt"), (const wchar_t *)0) == 0 ? 0 : 1;
}
