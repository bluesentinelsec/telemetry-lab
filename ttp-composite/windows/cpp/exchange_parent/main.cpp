/*
 * TTP composite: exchange_parent
 *
 * Rule under test
 *   Name:     WMI Backdoor Exchange Transport Agent
 *   Rule ID:  f437101a-c305-4280-4062-c0a4301377c0
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) where ParentImage ends with
 *             \EdgeTransport.exe and the child is not conhost.exe or the
 *             Exchange OleConverter.
 *
 * Behavior
 *   1. Start System32\hostname.exe and emit the computer name.
 *
 * Remarks
 *   The harness copies the measured program to the name EdgeTransport.exe; the
 *   matching Event 1 is the hostname.exe child, whose ParentImage is that
 *   EdgeTransport.exe.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"exchange_parent", L"hostname");
}
