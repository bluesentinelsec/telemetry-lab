/*
 * TTP composite: netcat_exec
 *
 * Rule under test
 *   Name:     Netcat Remote Code Execution in Container
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: Execution of ncat inside a container with a command-execution
 *             argument (--exec, --sh-exec, --exec, -e, -c or --lua-exec), or
 *             nc with -e or -c.
 *
 * Behavior
 *   1. Execute /usr/bin/ncat --exec "/usr/bin/printf NETCAT_OK" 198.18.0.1
 *      4444.
 *
 * Remarks
 *   Relies on a fixture peer at 198.18.0.1:4444 that records the received
 *   NETCAT_OK marker to /tmp/lab/received.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"netcat_exec")) return 0;
const char *args[] = {"/usr/bin/ncat", "--exec", "/usr/bin/printf NETCAT_OK", "198.18.0.1", "4444", NULL};
launch_verified(args, "", 0, NULL, NULL);
verify_bytes("/tmp/lab/received", "NETCAT_OK", 9);
std::cout << "CASE_OK netcat_exec\n";
return 0;
}
