/*
 * TTP composite: descriptor_actor
 *
 * Rule under test
 *   Name:     Deny Service Access Using Security Descriptor Tampering Via
 *             Sc.EXE
 *   Rule ID:  6cf82df3-3be9-1771-479c-ba6808f6cc96
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) for an image ending in \sc.exe
 *             (or OriginalFileName sc.exe) whose command line contains sdset
 *             together with a deny ACE (D;) and an interactive-user trustee
 *             (;IU).
 *
 * Behavior
 *   1. Launch C:\lab\fixtures\command-actors\sc.exe with arguments: sdset
 *      TelemetryMock D:(D;;RP;;;IU).
 *
 * Remarks
 *   sc.exe is a lab mock that serializes the DACL into a private
 *   mock-service.sd file rather than touching a real service; the deny ACE
 *   string D:(D;;RP;;;IU) is what satisfies the rule.
 */

#include <process.h>
#include <wchar.h>
#include <iostream>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        std::cout << "descriptor_actor\n";
        return 0;
    }
    if (argc != 4) return 2;
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    const wchar_t *actor = L"C:\\lab\\fixtures\\command-actors\\sc.exe";
    return _wspawnl(_P_WAIT, actor, actor, L"sdset", L"TelemetryMock", (active ? L"D:(D;;RP;;;IU)" : L"D:(A;;RP;;;IU)"), (const wchar_t *)0) == 0 ? 0 : 1;
}
