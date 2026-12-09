/*
 * TTP composite: web_child
 *
 * Rule under test
 *   Name:     Web Server Spawned Suspicious Child Process
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A web-server process spawns a child process whose name is in the
 *             suspicious-child list (curl, wget, nc, python, etc.) and is not
 *             a shell.
 *
 * Behavior
 *   1. Execute /usr/bin/curl -fsS --noproxy * http://198.18.0.1:18080/fixture
 *      and read the response.
 *
 * Remarks
 *   The program runs as an Apache CGI executable, so its parent is the web
 *   server; relies on a harness HTTP fixture service at 198.18.0.1:18080.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"web_child")) return 0;
const char *args[] = {"/usr/bin/curl", "-fsS", "--noproxy", "*", "http://198.18.0.1:18080/fixture", NULL};
launch_verified(args, "telemetry-lab-fixture\n", 0, NULL, NULL);
std::cout << "CASE_OK web_child\n";
return 0;
}
