/*
 * TTP composite: package_actor
 *
 * Rule under test
 *   Name:     Raspberry Robin Initial Execution From External Drive
 *   Rule ID:  86be35b0-e5e9-6514-3c8e-c58517919433
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 where the parent image ends in \cmd.exe with a
 *             command line containing /r and ending in .usb (or
 *             .bin/.ico/.lnk/.lo/.sv), the child image ends in \msiexec.exe
 *             with a /q switch, and the command line contains http: or https:.
 *
 * Behavior
 *   1. Start C:\lab\fixtures\command-actors\cmd.exe with the command line
 *      arguments /r package.usb.
 *   2. The cmd.exe fixture reads the manifest and launches the msiexec.exe
 *      fixture with a /q switch and an http(s) URL that resolves to a local
 *      marker file.
 *
 * Remarks
 *   cmd.exe and msiexec.exe are lab mocks under
 *   C:\lab\fixtures\command-actors, not the real system binaries; together
 *   they produce the parent/child chain and URL the rule matches.
 */

#include <process.h>
#include <wchar.h>
#include <iostream>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        std::cout << "package_actor\n";
        return 0;
    }
    if (argc != 4) return 2;
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    const wchar_t *actor = L"C:\\lab\\fixtures\\command-actors\\cmd.exe";
    return _wspawnl(_P_WAIT, actor, actor, L"/r", (active ? L"package.usb" : L"package.txt"), (const wchar_t *)0) == 0 ? 0 : 1;
}
