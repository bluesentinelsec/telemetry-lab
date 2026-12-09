/*
 * TTP composite: protected_shell
 *
 * Rule under test
 *   Name:     Run shell untrusted
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A shell process spawned below (descended from) a non-shell
 *             application such as a web, database or mail server.
 *
 * Behavior
 *   1. Execute /bin/sh -c "printf 'SHELL_OK\n'".
 *
 * Remarks
 *   The untrusted ancestry the rule requires is supplied by the harness, which
 *   launches this binary as a CGI executable under a real web server; the
 *   program itself only spawns /bin/sh.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"protected_shell")) return 0;
const char *args[] = {"/bin/sh", "-c", "printf 'SHELL_OK\\n'", NULL};
launch_verified(args, "SHELL_OK\n", 0, NULL, NULL);
std::cout << "CASE_OK protected_shell\n";
return 0;
}
