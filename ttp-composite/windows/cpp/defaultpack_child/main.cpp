/*
 * TTP composite: defaultpack_child
 *
 * Rule under test
 *   Name:     Uncommon Child Process Of Defaultpack.EXE
 *   Rule ID:  fd71efff-f3f2-de5e-dfea-ac3e2b457c35
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) where ParentImage ends with
 *             \DefaultPack.exe.
 *
 * Behavior
 *   1. Launch C:\lab\fixtures\defaultpack-mock\DefaultPack.exe, which in turn
 *      starts System32\hostname.exe and emits the computer name.
 *
 * Remarks
 *   DefaultPack.exe is a shared lab fixture; it, not the measured program, is
 *   the parent of the hostname.exe child whose Event 1 satisfies the rule.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"defaultpack_child", L"defaultpack");
}
