/*
 * TTP composite: sensitive_read
 *
 * Rule under test
 *   Name:     Read sensitive file untrusted
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A process that is not on the trusted-reader allowlist opens a
 *             sensitive file (such as /etc/shadow) for reading.
 *
 * Behavior
 *   1. Open /etc/shadow for reading and read its contents.
 *
 * Remarks
 *   /etc/shadow is a harness-prepared fixture.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"sensitive_read")) return 0;
    file_read("/etc/shadow");
    std::cout << "CASE_OK sensitive_read\n";
    return 0;
}
