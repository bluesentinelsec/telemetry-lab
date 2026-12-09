/*
 * TTP composite: playbook_filename
 *
 * Rule under test
 *   Name:     HackTool - RedMimicry Winnti Playbook Execution
 *   Rule ID:  2666b22a-9c81-6ff8-a1d6-fff365a6429c
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 where the image ends in \cmd.exe or \rundll32.exe
 *             and the command line contains gthread-3.6.dll (or
 *             \Windows\Temp\tmp.bat or sigcmm-2.4.dll).
 *
 * Behavior
 *   1. Start C:\Windows\System32\cmd.exe with the command line cmd.exe /d /c
 *      type gthread-3.6.dll, reading a file named gthread-3.6.dll in the
 *      working directory.
 *
 * Remarks
 *   The harness creates the gthread-3.6.dll text marker in the working
 *   directory; the match is on the cmd.exe command line, and the file is plain
 *   text, not a DLL.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"playbook_filename", L"marker_read");
}
