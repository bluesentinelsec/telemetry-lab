/*
 * TTP composite: binary_mkdir
 *
 * Rule under test
 *   Name:     Mkdir binary dirs
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A mkdir creating a directory under a system binary directory
 *             such as /usr/bin, by a process that is not a package manager.
 *
 * Behavior
 *   1. Create the directory /usr/bin/lab_directory.
 *   2. Remove the directory /usr/bin/lab_directory.
 */

#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"binary_mkdir")) return 0;
    CHECK(fs::create_directory("/usr/bin/lab_directory"));
    CHECK(fs::is_directory("/usr/bin/lab_directory"));
    CHECK(fs::remove("/usr/bin/lab_directory"));
    std::cout << "CASE_OK binary_mkdir\n";
    return 0;
}
