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

#include "../internal/common.h"
#include "../internal/utility.h"
int main(int argc,char **argv) {
if (!fixture_begin(argc,argv,"executable_chmod")) return 0;
CHECK(chmod("/tmp/lab/executable-mode",0700)==0); struct stat st; CHECK(stat("/tmp/lab/executable-mode",&st)==0); CHECK((st.st_mode&0777)==0700);
printf("CASE_OK executable_chmod\n");
}
