/*
 * TTP composite: trusted_server_read
 *
 * Rule under test
 *   Name:     Read sensitive file trusted after startup
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A trusted server process (such as nginx), more than five seconds
 *             after it started and not sshd, opens a sensitive file (such as
 *             /etc/shadow) for reading.
 *
 * Behavior
 *   1. Sleep for six seconds so the process is older than five seconds.
 *   2. Open /etc/shadow for reading and verify its contents.
 *
 * Remarks
 *   The program runs from a byte-identical copy staged under the name nginx on
 *   a private tmpfs; /etc/shadow is a harness-prepared fixture.
 */

#include <chrono>
#include <thread>
#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"trusted_server_read")) return 0;
    /* Runs as a web server (a runtime-staged copy named nginx). After more than five
       seconds of uptime, read the sensitive shadow fixture. */
    std::this_thread::sleep_for(std::chrono::seconds(6));
    file_read("/etc/shadow");
    std::cout << "CASE_OK trusted_server_read\n";
    return 0;
}
