/*
 * TTP composite: bulk_clear
 *
 * Rule under test
 *   Name:     Remove Bulk Data from Disk
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A process named shred, mkfs, or mke2fs being spawned.
 *
 * Behavior
 *   1. Execute /usr/bin/shred with -n 0 -z -s 64 against
 *      /tmp/lab/shred-target, overwriting the 64-byte file with zeros.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc, char **argv) {
 if (!fixture_begin(argc,argv,"bulk_clear")) return 0;
const char *args[] = {"/usr/bin/shred", "-n", "0", "-z", "-s", "64", "/tmp/lab/shred-target", NULL};
launch_verified(args, "", 0, NULL, NULL);
verify_bytes("/tmp/lab/shred-target", "\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000", 64);
std::cout << "CASE_OK bulk_clear\n";
return 0;
}
