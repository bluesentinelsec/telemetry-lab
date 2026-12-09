/*
 * TTP composite: shell_config_read
 *
 * Rule under test
 *   Name:     Read Shell Configuration File
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A non-shell program opens a shell configuration file (such as
 *             /root/.bashrc) for reading.
 *
 * Behavior
 *   1. Open /root/.bashrc for reading and verify its contents.
 *
 * Remarks
 *   /root/.bashrc is a harness-prepared fixture.
 */

#include "../internal/common.h"
#include "../internal/utility.h"
int main(int argc,char **argv) {
if (!fixture_begin(argc,argv,"shell_config_read")) return 0;
verify_bytes("/root/.bashrc", fixture_payload, sizeof(fixture_payload)-1);
printf("CASE_OK shell_config_read\n");
}
