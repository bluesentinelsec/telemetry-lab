/*
 * TTP composite: dns_indicator
 *
 * Rule under test
 *   Name:     DNS Query To Katz Stealer Domains
 *   Rule ID:  f6e9bad0-ca90-6f1c-c07d-c1b7b0e71d6c
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 22 (DNS query) where QueryName contains one of the
 *             Katz Stealer domains (katz-panel.com, katz-stealer.com,
 *             katzstealer.com, twist2katz.com).
 *
 * Behavior
 *   1. Resolve the name katz-panel.com.localhost with the Windows resolver and
 *      print the returned loopback address.
 *   2. Flush output and sleep about five seconds so Sysmon can attribute the
 *      query to the still-running process.
 *
 * Remarks
 *   The harness supplies katz-panel.com.localhost, an indicator-shaped
 *   subdomain of localhost that resolves to loopback locally; no external DNS
 *   traffic occurs.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"dns_indicator", L"dns");
}
