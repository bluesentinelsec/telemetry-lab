/*
 * TTP composite: help_parent
 *
 * Rule under test
 *   Name:     HTML Help HH.EXE Suspicious Child Process
 *   Rule ID:  904c8b37-1597-cbe5-228c-dae38370f0b4
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) where ParentImage ends with
 *             \hh.exe and the child image ends with one of the listed
 *             interpreters/LOLBins such as \cmd.exe.
 *
 * Behavior
 *   1. Start System32\cmd.exe with arguments /d /c ver and emit the Windows
 *      version string.
 *
 * Remarks
 *   The harness copies the measured program to the name hh.exe; the matching
 *   Event 1 is the cmd.exe child, whose ParentImage is that hh.exe.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"help_parent", L"version");
}
