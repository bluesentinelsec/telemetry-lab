/*
 * TTP composite: retained_marker
 *
 * Rule under test
 *   Name:     Process Deletion of Its Own Executable
 *   Rule ID:  766801b0-43ea-0fe5-ea5c-5a63415dceea
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 23 or 26 (file delete) where the deleted
 *             TargetFilename equals the deleting process's own Image path.
 *
 * Behavior
 *   1. Start the fixture C:\lab\study-probes\DailyMarker.exe.
 *   2. The DailyMarker.exe fixture deletes its own executable file, releasing
 *      one of the two hard links to its backing image.
 *
 * Remarks
 *   The harness stages DailyMarker.exe and RetainedMarker.exe as two hard
 *   links to one backing image; the marker-maintenance fixture, not the
 *   composite, performs the self-deletion, and the harness confirms the
 *   backing image and its SHA-256 survive.
 */

#include <process.h>
#include <wchar.h>
#include <iostream>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        std::cout << "retained_marker\n";
        return 0;
    }
    if (argc != 4) return 2;
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    const wchar_t *actor = active ? L"C:\\lab\\study-probes\\DailyMarker.exe"
                                  : L"C:\\lab\\study-probes\\RetainedMarker.exe";
    return _wspawnl(_P_WAIT, actor, actor, (const wchar_t *)0) == 0 ? 0 : 1;
}
