/*
 * TTP composite: interactive_recon
 *
 * Rule under test
 *   Name:     Basic Interactive Reconnaissance
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A reconnaissance command (w, whoami, id, who, or uname) being
 *             spawned with a controlling terminal and as its process-group
 *             leader.
 *
 * Behavior
 *   1. Execute /usr/bin/script -q -e -c 'exec /usr/bin/id -u' /dev/null, which
 *      runs /usr/bin/id -u under a pseudo-terminal.
 *
 * Remarks
 *   The id command runs with a controlling terminal and as process-group
 *   leader because script allocates a pseudo-terminal; the rule requires both.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"interactive_recon")) return 0;
const char *args[] = {"/usr/bin/script", "-q", "-e", "-c", "exec /usr/bin/id -u", "/dev/null", NULL};
launch_verified(args, "0\r\n", 0, NULL, NULL);
std::cout << "CASE_OK interactive_recon\n";
return 0;
}
