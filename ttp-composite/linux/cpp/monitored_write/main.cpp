/*
 * TTP composite: monitored_write
 *
 * Rule under test
 *   Name:     Write below monitored dir
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: Opening a file for writing below a monitored system directory
 *             such as /boot, /lib, /usr/lib, /usr/local/bin or /root/.ssh.
 *
 * Behavior
 *   1. Open /boot/lab_fixture with O_WRONLY, O_CREAT and O_TRUNC and write the
 *      fixture payload.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"monitored_write")) return 0;
    file_write("/boot/lab_fixture");
    std::cout << "CASE_OK monitored_write\n";
    return 0;
}
