/*
 * TTP composite: repository_write
 *
 * Rule under test
 *   Name:     Update Package Repository
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A non-package-manager process opens a package-repository
 *             configuration file (such as one under /etc/apt/sources.list.d/)
 *             for writing.
 *
 * Behavior
 *   1. Open /etc/apt/sources.list.d/lab.list for writing and write the payload
 *      bytes.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"repository_write")) return 0;
    file_write("/etc/apt/sources.list.d/lab.list");
    std::cout << "CASE_OK repository_write\n";
    return 0;
}
