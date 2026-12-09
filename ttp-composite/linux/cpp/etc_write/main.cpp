/*
 * TTP composite: etc_write
 *
 * Rule under test
 *   Name:     Write below etc
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A file directly below /etc opened for writing, outside the
 *             stock-excluded paths.
 *
 * Behavior
 *   1. Create and write the fixture payload to /etc/lab_fixture.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"etc_write")) return 0;
    file_write("/etc/lab_fixture");
    std::cout << "CASE_OK etc_write\n";
    return 0;
}
