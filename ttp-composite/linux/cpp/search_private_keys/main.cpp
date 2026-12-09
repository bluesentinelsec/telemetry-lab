/*
 * TTP composite: search_private_keys
 *
 * Rule under test
 *   Name:     Search Private Keys or Passwords
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A grep process is launched with an argument containing a
 *             private-key or password marker such as BEGIN PRIVATE.
 *
 * Behavior
 *   1. Execute /usr/bin/grep with arguments "BEGIN PRIVATE" and
 *      /tmp/lab/key-search.
 *
 * Remarks
 *   /tmp/lab/key-search is a synthetic text fixture staged by the harness.
 */

#include "../internal/common.hpp"
#include "../internal/launch_fixture.h"

int main(int argc,char **argv) {
    if (!fixture_begin(argc,argv,"search_private_keys")) return 0;
    const char *args[] = {"/usr/bin/grep", "BEGIN PRIVATE", "/tmp/lab/key-search", NULL};
    launch_checked(args, "BEGIN PRIVATE KEY telemetry-lab\n", NULL, NULL);
    std::cout << "CASE_OK search_private_keys\n";
    return 0;
}
