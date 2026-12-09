/*
 * TTP composite: update_filename
 *
 * Rule under test
 *   Name:     Goofy Guineapig Backdoor IOC
 *   Rule ID:  92eb9d11-401e-4a2c-9cf9-3caab548c9ba
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 11 (file create) where TargetFilename is exactly
 *             C:\ProgramData\GoogleUpdate\config.dat (or GoogleUpdate.exe,
 *             GoogleUpdate\tmp.bat or goopdate.dll).
 *
 * Behavior
 *   1. Copy inert text into a new file at
 *      C:\ProgramData\GoogleUpdate\config.dat.
 *
 * Remarks
 *   The harness creates the C:\ProgramData\GoogleUpdate directory only when it
 *   is absent and supplies the source and destination; a pre-existing
 *   directory aborts the attempt.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"update_filename", L"copy");
}
