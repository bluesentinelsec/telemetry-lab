/*
 * TTP composite: dns_directory
 *
 * Rule under test
 *   Name:     DNS Server Discovery Via LDAP Query
 *   Rule ID:  2701ad60-af1a-a2fc-c2ff-fea10af75a0b
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 22 (DNS query) where QueryName starts with _ldap.
 *             and the querying image is not under Program Files or Windows,
 *             not a browser, and not an unknown or null process.
 *
 * Behavior
 *   1. Resolve the name _ldap.fixture.localhost with the Windows resolver and
 *      print the returned loopback address.
 *   2. Flush output and sleep about five seconds so Sysmon can attribute the
 *      query to the still-running process.
 *
 * Remarks
 *   The harness supplies the query name _ldap.fixture.localhost, which
 *   resolves to a loopback address locally; no external DNS traffic occurs.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"dns_directory", L"dns");
}
