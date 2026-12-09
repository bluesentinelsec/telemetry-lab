/*
 * TTP composite: delete_log
 *
 * Rule under test
 *   Name:     TeamViewer Log File Deleted
 *   Rule ID:  8984fd15-594d-6d0d-fca6-2e1bebbab4dd
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 23 or 26 (file delete) where TargetFilename
 *             contains \TeamViewer_ and ends with .log, and the deleting image
 *             is not C:\Windows\system32\svchost.exe.
 *
 * Behavior
 *   1. Delete the file named TeamViewer_fixture.log supplied in the working
 *      directory.
 *
 * Remarks
 *   The harness pre-seeds the TeamViewer_fixture.log file (with inert bytes)
 *   and passes its path; the TeamViewer_-prefixed .log name that the rule keys
 *   on is supplied by the harness.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"delete_log", L"delete");
}
