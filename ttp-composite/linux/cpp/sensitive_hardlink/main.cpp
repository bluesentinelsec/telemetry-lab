/*
 * TTP composite: sensitive_hardlink
 *
 * Rule under test
 *   Name:     Create Hardlink Over Sensitive Files
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A hard link is created whose target is one of a curated set of
 *             sensitive files (such as /etc/shadow).
 *
 * Behavior
 *   1. Create a hard link at /tmp/lab/hard pointing to /etc/shadow.
 *   2. Verify the link and target share the same device and inode, then remove
 *      the link.
 *
 * Remarks
 *   /etc/shadow is a harness-prepared fixture; link and target are on the same
 *   filesystem (both under the container root).
 */

#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"sensitive_hardlink")) return 0;
    fs::create_hard_link("/etc/shadow", "/tmp/lab/hard");
    CHECK(fs::equivalent("/etc/shadow", "/tmp/lab/hard"));
    CHECK(fs::remove("/tmp/lab/hard"));
    std::cout << "CASE_OK sensitive_hardlink\n";
    return 0;
}
