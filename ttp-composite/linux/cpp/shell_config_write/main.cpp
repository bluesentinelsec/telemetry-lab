/*
 * TTP composite: shell_config_write
 *
 * Rule under test
 *   Name:     Modify Shell Configuration File
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A non-shell program opens a shell configuration file (such as
 *             /root/.bashrc) for writing.
 *
 * Behavior
 *   1. Open /root/.bashrc for writing and write the payload bytes.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"shell_config_write")) return 0;
    file_write("/root/.bashrc");
    std::cout << "CASE_OK shell_config_write\n";
    return 0;
}
