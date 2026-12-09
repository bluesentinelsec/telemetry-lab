/*
 * TTP composite: support_child
 *
 * Rule under test
 *   Name:     Remote Access Tool - ScreenConnect Remote Command Execution
 *   Rule ID:  64630d4d-2216-4b0c-5d32-0c63bf9d7be0
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 where the parent image ends in
 *             \ScreenConnect.ClientService.exe, the child image ends in
 *             \cmd.exe (or OriginalFileName is Cmd.Exe), and the child command
 *             line contains \TEMP\ScreenConnect\.
 *
 * Behavior
 *   1. Start C:\Windows\System32\cmd.exe with the command line cmd.exe /d /c
 *      type .\Temp\ScreenConnect\marker.txt, reading a marker file under
 *      Temp\ScreenConnect in the working directory.
 *
 * Remarks
 *   The harness stages the program under the name
 *   ScreenConnect.ClientService.exe so it is the parent image the rule
 *   requires, and creates the Temp\ScreenConnect\marker.txt fixture it reads.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"support_child", L"support_read");
}
