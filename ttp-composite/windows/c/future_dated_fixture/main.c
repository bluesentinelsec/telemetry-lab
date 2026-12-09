/*
 * TTP composite: future_dated_fixture
 *
 * Rule under test
 *   Name:     File Creation Date Changed to Another Year
 *   Rule ID:  1117f7b2-3f59-682b-ad07-081d44ae5ddb
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 2 (file creation time changed) where
 *             PreviousCreationUtcTime starts with '202' while the new
 *             CreationUtcTime does not, outside Program Files and the listed
 *             update processes.
 *
 * Behavior
 *   1. Create a new file calendar-fixture.txt with CREATE_NEW.
 *   2. Set its NTFS creation time to 2031-01-01 UTC.
 *
 * Remarks
 *   The file's original creation time (year 202x) is the
 *   PreviousCreationUtcTime the rule keys on, and the new year 2031 keeps the
 *   rule's same-decade CreationUtcTime filter from applying.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"future_dated_fixture", L"calendar");
}
