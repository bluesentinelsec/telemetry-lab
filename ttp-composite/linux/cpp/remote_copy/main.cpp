/*
 * TTP composite: remote_copy
 *
 * Rule under test
 *   Name:     Launch Remote File Copy Tools in Container
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: Execution of a remote file-copy tool (rsync, scp, sftp or dcp)
 *             inside a container.
 *
 * Behavior
 *   1. Execute /usr/bin/rsync --port=1873 rsync://198.18.0.1/fixture/payload
 *      /tmp/lab/transferred and verify the transferred content.
 *
 * Remarks
 *   Relies on a fixture rsync daemon at 198.18.0.1:1873.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"remote_copy")) return 0;
const char *args[] = {"/usr/bin/rsync", "--port=1873", "rsync://198.18.0.1/fixture/payload", "/tmp/lab/transferred", NULL};
launch_verified(args, "", 0, NULL, NULL);
verify_bytes("/tmp/lab/transferred", "telemetry-lab-fixture\n", 22);
std::cout << "CASE_OK remote_copy\n";
return 0;
}
