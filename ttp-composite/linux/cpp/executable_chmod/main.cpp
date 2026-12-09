/*
 * TTP composite: executable_chmod
 *
 * Rule under test
 *   Name:     Container Drift Detected (chmod)
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A chmod inside a container that adds an execute bit (owner,
 *             group, or other) to a file and succeeds.
 *
 * Behavior
 *   1. Change the mode of /tmp/lab/executable-mode to 0700, adding the
 *      owner-execute bit.
 *
 * Remarks
 *   Relies on the fixture file prepared by the harness.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc,char **argv) {
if (!fixture_begin(argc,argv,"executable_chmod")) return 0;
fs::permissions("/tmp/lab/executable-mode",fs::perms::owner_all,fs::perm_options::replace); CHECK((fs::status("/tmp/lab/executable-mode").permissions() & fs::perms::mask)==fs::perms::owner_all);
std::cout << "CASE_OK executable_chmod\n";
}
