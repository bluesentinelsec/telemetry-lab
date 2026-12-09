/*
 * TTP composite: web_shell
 *
 * Rule under test
 *   Name:     Web Server Spawned Shell
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A web-server process spawns a shell (sh, bash, etc.), excluding
 *             command lines beginning "sh -c /usr/bin" or containing
 *             healthcheck.
 *
 * Behavior
 *   1. Execute /bin/sh -c "printf 'SHELL_OK\n'" and read its output.
 *
 * Remarks
 *   The program runs as an Apache CGI executable, so its parent is the web
 *   server.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"web_shell")) return 0;
const char *args[] = {"/bin/sh", "-c", "printf 'SHELL_OK\\n'", NULL};
launch_verified(args, "SHELL_OK\n", 0, NULL, NULL);
std::cout << "CASE_OK web_shell\n";
return 0;
}
