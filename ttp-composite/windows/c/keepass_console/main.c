/*
 * TTP composite: keepass_console
 *
 * Rule under test
 *   Name:     Remote Thread Created In KeePass.EXE
 *   Rule ID:  530de1f5-9a4f-de84-01fd-77d76d53e31e
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 8 (create remote thread) where TargetImage ends
 *             with \KeePass.exe.
 *
 * Behavior
 *   1. Start C:\lab\fixtures\keepass-mock\KeePass.exe with command line
 *      KeePass.exe --console-shutdown in a new process group and wait for it
 *      to drop a ready marker.
 *   2. Send a Ctrl+Break console control event to the child and wait for it to
 *      exit.
 *
 * Remarks
 *   The remote thread into KeePass.exe is the control-handler thread Windows
 *   injects to deliver the console event, not a thread the program creates
 *   explicitly. KeePass.exe is a lab fixture.
 */

#include "../../common/console_child.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("keepass_console");
        return 0;
    }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    PROCESS_INFORMATION child;
    if (!start_console_fixture(&child)) return 1;
    BOOL requested = FALSE;
    for (unsigned i = 0; i < 300; ++i) {
        if (GetFileAttributesW(L"ready") != INVALID_FILE_ATTRIBUTES) {
            if (wcscmp(argv[1], L"active") == 0) {
                requested = GenerateConsoleCtrlEvent(CTRL_BREAK_EVENT, child.dwProcessId);
            } else {
                FILE *finish = fopen("finish", "wb");
                requested = finish && fclose(finish) == 0;
            }
            break;
        }
        if (WaitForSingleObject(child.hProcess, 20) != WAIT_TIMEOUT) break;
    }
    BOOL exited = fixture_exited_ok(child.hProcess);
    CloseHandle(child.hProcess);
    if (!requested || !exited) return 1;
    printf("%lu\n", (unsigned long)child.dwProcessId);
    return 0;
}
