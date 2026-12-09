/*
 * TTP composite: ssh_read
 *
 * Rule under test
 *   Name:     Read ssh information
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A non-ssh program opens a file or directory under a user's .ssh
 *             directory (including /root/.ssh) for reading.
 *
 * Behavior
 *   1. Open /root/.ssh/lab_key for reading and read its contents.
 *
 * Remarks
 *   /root/.ssh/lab_key is a harness-prepared fixture.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"ssh_read")) return 0;
    file_read("/root/.ssh/lab_key");
    std::cout << "CASE_OK ssh_read\n";
    return 0;
}
