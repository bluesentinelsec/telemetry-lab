/*
 * TTP composite: sensitive_symlink
 *
 * Rule under test
 *   Name:     Create Symlink Over Sensitive Files
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A symbolic link is created pointing at one of a curated set of
 *             sensitive files or directories (such as /etc/shadow).
 *
 * Behavior
 *   1. Create a symbolic link at /tmp/lab/link pointing to /etc/shadow, then
 *      remove it.
 */

#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"sensitive_symlink")) return 0;
    fs::create_symlink("/etc/shadow", "/tmp/lab/link");
    CHECK(fs::read_symlink("/tmp/lab/link") == "/etc/shadow");
    CHECK(fs::remove("/tmp/lab/link"));
    std::cout << "CASE_OK sensitive_symlink\n";
    return 0;
}
