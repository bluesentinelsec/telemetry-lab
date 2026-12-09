/*
 * TTP composite: k8s_client
 *
 * Rule under test
 *   Name:     Kubernetes Client Tool Launched in Container
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: Execution of a process named docker, kubectl or crictl inside a
 *             container.
 *
 * Behavior
 *   1. Execute /usr/bin/docker --version.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"k8s_client")) return 0;
const char *args[] = {"/usr/bin/docker", "--version", NULL};
launch_verified(args, "Docker version ", 1, NULL, NULL);
std::cout << "CASE_OK k8s_client\n";
return 0;
}
