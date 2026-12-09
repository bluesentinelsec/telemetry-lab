/*
 * TTP composite: privileged_debugfs
 *
 * Rule under test
 *   Name:     Debugfs Launched in Privileged Container
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: Execution of debugfs inside a privileged container.
 *
 * Behavior
 *   1. Execute /usr/sbin/debugfs -R "cat /marker" /tmp/lab/filesystem.img and
 *      read the fixture payload it prints.
 *
 * Remarks
 *   Requires a privileged container and the filesystem-image fixture
 *   /tmp/lab/filesystem.img, both prepared by the harness.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"privileged_debugfs")) return 0;
const char *args[] = {"/usr/sbin/debugfs", "-R", "cat /marker", "/tmp/lab/filesystem.img", NULL};
launch_verified(args, "telemetry-lab-fixture\n", 0, NULL, NULL);
std::cout << "CASE_OK privileged_debugfs\n";
return 0;
}
