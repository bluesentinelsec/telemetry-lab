/*
 * TTP composite: setid_mode
 *
 * Rule under test
 *   Name:     Set Setuid or Setgid bit
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A chmod sets the setuid or setgid bit on a file.
 *
 * Behavior
 *   1. Open /tmp/lab/mode for writing and write the payload bytes.
 *   2. Chmod /tmp/lab/mode to mode 0600 with the setuid bit set.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"setid_mode")) return 0;
    file_write("/tmp/lab/mode");
    fs::permissions("/tmp/lab/mode", fs::perms::owner_read | fs::perms::owner_write | fs::perms::set_uid);
    CHECK((fs::status("/tmp/lab/mode").permissions() & fs::perms::set_uid) != fs::perms::none);
    std::cout << "CASE_OK setid_mode\n";
    return 0;
}
