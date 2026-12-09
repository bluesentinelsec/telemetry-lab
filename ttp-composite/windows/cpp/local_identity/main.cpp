/*
 * TTP composite: local_identity
 *
 * Rule under test
 *   Name:     Potential CobaltStrike Process Patterns
 *   Rule ID:  4fa70927-1d1a-8d72-74b9-1ac6902d8e46
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) where the command line ends
 *             with cmd.exe /C whoami and ParentImage starts with C:\Temp\.
 *
 * Behavior
 *   1. Start System32\cmd.exe with arguments /C whoami and compare the child's
 *      output against the independently queried current account.
 *
 * Remarks
 *   The rule requires the parent image under C:\Temp\, so the harness runs the
 *   measured program from C:\Temp\; the whoami child's Event 1 carries that
 *   parent path and the matching command line. The text of the child's command
 *   line is produced by each language's process-creation API and is not
 *   identical across builds.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"local_identity", L"identity");
}
