/*
 * TTP composite: package_manager_query
 *
 * Rule under test
 *   Name:     Launch Package Management Process in Container
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: Execution of a package-management binary (such as dpkg or apt)
 *             inside a container by a user other than _apt.
 *
 * Behavior
 *   1. Execute /usr/bin/dpkg --print-architecture.
 */

#include "../internal/common.hpp"
#include "../internal/launch_fixture.h"

int main(int argc,char **argv) {
    if (!fixture_begin(argc,argv,"package_manager_query")) return 0;
    const char *args[] = {"/usr/bin/dpkg", "--print-architecture", NULL};
    launch_checked(args, "amd64\n", NULL, NULL);
    std::cout << "CASE_OK package_manager_query\n";
    return 0;
}
