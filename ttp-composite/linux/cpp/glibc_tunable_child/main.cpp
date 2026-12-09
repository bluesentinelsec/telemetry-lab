/*
 * TTP composite: glibc_tunable_child
 *
 * Rule under test
 *   Name:     Potential Local Privilege Escalation via Environment Variables
 *             Misuse
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A process spawned with the GLIBC_TUNABLES environment variable
 *             present in its environment.
 *
 * Behavior
 *   1. Execute /opt/coverage/helper with the environment variable
 *      GLIBC_TUNABLES=glibc.malloc.trim_threshold=131072 set, and read its
 *      output.
 *
 * Remarks
 *   Exercises only the environment-variable predicate, not the glibc CVE.
 */

#include "../internal/common.hpp"
#include "../internal/launch_fixture.h"

int main(int argc,char **argv) {
    if (!fixture_begin(argc,argv,"glibc_tunable_child")) return 0;
    const char *args[] = {"/opt/coverage/helper", NULL};
    launch_checked(args, "HELPER_OK\n", "GLIBC_TUNABLES", "glibc.malloc.trim_threshold=131072");
    std::cout << "CASE_OK glibc_tunable_child\n";
    return 0;
}
