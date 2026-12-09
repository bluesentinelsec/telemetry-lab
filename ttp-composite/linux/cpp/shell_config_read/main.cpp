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

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc,char **argv) {
if (!fixture_begin(argc,argv,"shell_config_read")) return 0;
std::ifstream f("/root/.bashrc"); CHECK(f.is_open()); std::string s((std::istreambuf_iterator<char>(f)),{}); CHECK(s==fixture_payload);
std::cout << "CASE_OK shell_config_read\n";
}
