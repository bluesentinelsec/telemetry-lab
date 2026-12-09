/*
 * TTP composite: binary_write
 *
 * Rule under test
 *   Name:     Write below binary dir
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A file under a system binary directory such as /usr/bin opened
 *             for writing, by a process that is not a package manager.
 *
 * Behavior
 *   1. Create and write the fixture payload to /usr/bin/lab_fixture.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"binary_write")) return 0;
    file_write("/usr/bin/lab_fixture");
    std::cout << "CASE_OK binary_write\n";
    return 0;
}
