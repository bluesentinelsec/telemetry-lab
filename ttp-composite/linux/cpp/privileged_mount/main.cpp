/*
 * TTP composite: privileged_mount
 *
 * Rule under test
 *   Name:     Mount Launched in Privileged Container
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: Execution of the mount binary inside a privileged container.
 *
 * Behavior
 *   1. Execute /usr/bin/mount --bind /tmp/lab/mount-source
 *      /tmp/lab/mount-target.
 *
 * Remarks
 *   Requires a privileged container; it bind-mounts a container-owned fixture
 *   directory (/tmp/lab/mount-source), never a host resource.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"privileged_mount")) return 0;
const char *args[] = {"/usr/bin/mount", "--bind", "/tmp/lab/mount-source", "/tmp/lab/mount-target", NULL};
launch_verified(args, "", 0, NULL, NULL);
verify_bytes("/tmp/lab/mount-target/payload", "telemetry-lab-fixture\n", 22);
std::cout << "CASE_OK privileged_mount\n";
return 0;
}
