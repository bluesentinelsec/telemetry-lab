/*
 * TTP composite: shell_network
 *
 * Rule under test
 *   Name:     System procs network activity
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A shell or system binary (here bash) sends or receives IP
 *             network traffic.
 *
 * Behavior
 *   1. Execute /bin/bash -c "exec 3<>/dev/tcp/198.18.0.1/4445; cat <&3",
 *      opening a TCP connection to 198.18.0.1:4445 and reading the peer's
 *      bytes.
 *
 * Remarks
 *   Relies on a harness fixture peer listening on 198.18.0.1:4445 (a separate
 *   container sharing the network namespace).
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"shell_network")) return 0;
const char *args[] = {"/bin/bash", "-c", "exec 3<>/dev/tcp/198.18.0.1/4445; cat <&3", NULL};
launch_verified(args, "telemetry-lab-fixture\n", 0, NULL, NULL);
std::cout << "CASE_OK shell_network\n";
return 0;
}
