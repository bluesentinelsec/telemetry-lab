/*
 * TTP composite: ingress_copy
 *
 * Rule under test
 *   Name:     Launch Ingress Remote File Copy Tools in Container
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A remote file-copy tool being spawned inside a container: wget,
 *             or curl invoked with an output flag such as -o or -O.
 *
 * Behavior
 *   1. Execute /usr/bin/curl with -fsS --noproxy * to download
 *      http://198.18.0.1:18080/fixture to /tmp/lab/downloaded.
 *
 * Remarks
 *   The target is an isolated HTTP fixture served by the harness.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"ingress_copy")) return 0;
const char *args[] = {"/usr/bin/curl", "-fsS", "--noproxy", "*", "http://198.18.0.1:18080/fixture", "-o", "/tmp/lab/downloaded", NULL};
launch_verified(args, "", 0, NULL, NULL);
verify_bytes("/tmp/lab/downloaded", "telemetry-lab-fixture\n", 22);
std::cout << "CASE_OK ingress_copy\n";
return 0;
}
