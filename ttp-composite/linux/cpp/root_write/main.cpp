/*
 * TTP composite: root_write
 *
 * Rule under test
 *   Name:     Write below root
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A process opens a file directly under / or /root for writing,
 *             outside a set of known-benign root paths.
 *
 * Behavior
 *   1. Open /root/lab_fixture for writing and write the payload bytes.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"root_write")) return 0;
    file_write("/root/lab_fixture");
    std::cout << "CASE_OK root_write\n";
    return 0;
}
