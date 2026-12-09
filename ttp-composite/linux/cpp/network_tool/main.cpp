/*
 * TTP composite: network_tool
 *
 * Rule under test
 *   Name:     Launch Suspicious Network Tool in Container
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: Execution of a suspicious network tool (nc, ncat, nmap, socat,
 *             tcpdump, telnet, etc.) inside a container.
 *
 * Behavior
 *   1. Execute /usr/bin/ncat --recv-only 198.18.0.1 4445 and read the fixture
 *      payload it prints.
 *
 * Remarks
 *   Relies on a fixture peer at 198.18.0.1:4445 serving the payload.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"network_tool")) return 0;
const char *args[] = {"/usr/bin/ncat", "--recv-only", "198.18.0.1", "4445", NULL};
launch_verified(args, "telemetry-lab-fixture\n", 0, NULL, NULL);
std::cout << "CASE_OK network_tool\n";
return 0;
}
