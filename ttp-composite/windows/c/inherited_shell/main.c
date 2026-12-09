/*
 * TTP composite: inherited_shell
 *
 * Rule under test
 *   Name:     Elevated System Shell Spawned
 *   Rule ID:  c005c1ff-e6dd-15e5-b3bb-fe0dc1dd67bf
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) for a shell image (cmd.exe,
 *             powershell.exe, powershell_ise.exe or pwsh.exe, by image name or
 *             OriginalFileName) whose User is an AUTHORITY/SYSTEM account with
 *             LogonId 0x3e7.
 *
 * Behavior
 *   1. Start System32\cmd.exe with arguments /d /c ver and emit the Windows
 *      version string.
 *
 * Remarks
 *   The program does nothing to elevate; the rule's logon predicate (SYSTEM
 *   user, LogonId 0x3e7) is satisfied only because the harness runs the
 *   measured program under a LocalSystem token, which the cmd.exe child
 *   inherits.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"inherited_shell", L"version");
}
