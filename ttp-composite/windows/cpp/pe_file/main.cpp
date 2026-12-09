/*
 * TTP composite: pe_file
 *
 * Rule under test
 *   Name:     Sysmon File Executable Creation Detected
 *   Rule ID:  637b003b-0264-fc60-1767-d6a688a5e302
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Any Sysmon Event 29 (file executable detected), i.e. any PE
 *             written into a monitored directory.
 *
 * Behavior
 *   1. Copy a Windows PE byte-for-byte into a new file named copy.exe in the
 *      monitored run directory.
 *
 * Remarks
 *   The harness forces the destination into the monitored run directory and
 *   supplies the source (the system System32\whoami.exe).
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"pe_file", L"copy");
}
