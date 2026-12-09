/*
 * TTP composite: owned_process
 *
 * Rule under test
 *   Name:     Uncommon Process Access Rights For Target Image
 *   Rule ID:  0d9cc92d-3ed8-beeb-dea9-8447f14fc31e
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 10 (process access) where TargetImage ends in
 *             \calc.exe, \calculator.exe, \mspaint.exe, \notepad.exe,
 *             \ping.exe, \wordpad.exe or \write.exe and GrantedAccess is
 *             0x1FFFFF (PROCESS_ALL_ACCESS).
 *
 * Behavior
 *   1. Start C:\lab\fixtures\command-actors\calc.exe.
 *   2. Open a handle to that child with PROCESS_ALL_ACCESS (0x1FFFFF) and read
 *      its PID back through the handle.
 *   3. Wait for the child to exit.
 *
 * Remarks
 *   calc.exe here is a lab-provisioned fixture, not the Windows calculator.
 */

#include "../../common/owned_process.h"
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "owned_process\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    return inspect_owned_child(mode == L"active");
}
