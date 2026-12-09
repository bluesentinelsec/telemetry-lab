/*
 * TTP composite: dns_timestamp
 *
 * Rule under test
 *   Name:     Unusual File Modification by dns.exe
 *   Rule ID:  f1b70b86-3772-c2b6-9b57-16a6f0b57e98
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 2 (file creation time changed) where Image ends
 *             with \dns.exe and the target filename does not end with
 *             \dns.log.
 *
 * Behavior
 *   1. Create a new file calendar-fixture.txt with CREATE_NEW.
 *   2. Set its NTFS creation time to 2031-01-01 UTC.
 *
 * Remarks
 *   The harness copies the measured program to the name dns.exe so that the
 *   file-change event's Image matches; the target is calendar-fixture.txt,
 *   which keeps the rule's \dns.log filter from applying.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"dns_timestamp", L"calendar");
}
