/*
 * TTP composite: dev_file
 *
 * Rule under test
 *   Name:     Create files below dev
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A regular file created directly under /dev (creat, or open with
 *             O_CREAT) by a process that is not a known device-management
 *             binary.
 *
 * Behavior
 *   1. Create and write the fixture payload to /dev/lab_fixture.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"dev_file")) return 0;
    file_write("/dev/lab_fixture");
    std::cout << "CASE_OK dev_file\n";
    return 0;
}
