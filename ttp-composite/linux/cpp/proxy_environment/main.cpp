/*
 * TTP composite: proxy_environment
 *
 * Rule under test
 *   Name:     Program run with disallowed http proxy env
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: Execution of curl or wget with an HTTP_PROXY environment
 *             variable set.
 *
 * Behavior
 *   1. Execute /usr/bin/curl -fsS --noproxy "*"
 *      http://198.18.0.1:18080/fixture with the HTTP_PROXY environment
 *      variable set to http://198.18.0.1:18081.
 *
 * Remarks
 *   HTTP_PROXY is set only to satisfy the rule; curl is passed --noproxy "*",
 *   so the actual request goes directly to the fixture at 198.18.0.1:18080 and
 *   the proxy is never used.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"proxy_environment")) return 0;
const char *args[] = {"/usr/bin/curl", "-fsS", "--noproxy", "*", "http://198.18.0.1:18080/fixture", NULL};
launch_verified(args, "telemetry-lab-fixture\n", 0, "HTTP_PROXY", "http://198.18.0.1:18081");
std::cout << "CASE_OK proxy_environment\n";
return 0;
}
