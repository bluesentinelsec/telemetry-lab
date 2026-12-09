/*
 * TTP composite: release_agent_write
 *
 * Rule under test
 *   Name:     Detect release_agent File Container Escapes
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: Opening a file whose name ends in release_agent for writing, by
 *             a process inside a container that is uid 0 (or holds
 *             CAP_DAC_OVERRIDE) and whose effective capabilities include
 *             CAP_SYS_ADMIN.
 *
 * Behavior
 *   1. Open /tmp/lab/release_agent with O_WRONLY, O_CREAT and O_TRUNC and
 *      write the fixture payload.
 *
 * Remarks
 *   Requires CAP_SYS_ADMIN, granted by the harness. It writes a fixture file
 *   named release_agent under /tmp/lab, not a real cgroup release_agent file.
 */

#include "../internal/file_io.hpp"

int main(int argc,char **argv) {
    if (!fixture_begin(argc,argv,"release_agent_write")) return 0;
    file_write("/tmp/lab/release_agent");
    std::cout << "CASE_OK release_agent_write\n";
    return 0;
}
