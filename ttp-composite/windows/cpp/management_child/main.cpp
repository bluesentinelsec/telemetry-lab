/*
 * TTP composite: management_child
 *
 * Rule under test
 *   Name:     ManageEngine Endpoint Central Dctask64.EXE Potential Abuse
 *   Rule ID:  17d0fe9a-8771-ca6b-faff-84778a0ee63c
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) where Image ends with
 *             \dctask64.exe (or the hash is a listed dctask64 IMPHASH) and the
 *             command line contains one of ' executecmd64 ', ' invokeexe ' or
 *             ' injectDll '.
 *
 * Behavior
 *   1. Run under a command line containing invokeexe hostname.
 *   2. Start System32\hostname.exe and emit the computer name.
 *
 * Remarks
 *   The harness copies the measured program to the name dctask64.exe and
 *   supplies the invokeexe hostname arguments; the matching Event 1 is the
 *   measured dctask64.exe process's own creation.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    if (argc == 4 && wcscmp(argv[1], L"control") != 0) {
        if (wcscmp(argv[1], L"active") || wcscmp(argv[2], L"invokeexe") ||
            wcscmp(argv[3], L"hostname")) return 2;
        return system_operation(L"hostname", argv[2], argv[3]);
    }
    return run_case(argc, argv, L"management_child", L"hostname");
}
