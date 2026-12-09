/*
 * TTP composite: hidden_file
 *
 * Rule under test
 *   Name:     Create Hidden Files or Directories
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A hidden file or directory being created (a file opened with
 *             O_CREAT, or a mkdir or rename, whose path contains a /.-prefixed
 *             component), outside stock-excluded hidden directories.
 *
 * Behavior
 *   1. Create /tmp/lab/.hidden-fixture with open(O_CREAT|O_EXCL) and write the
 *      fixture payload.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc,char **argv) {
if (!fixture_begin(argc,argv,"hidden_file")) return 0;
std::ofstream f("/tmp/lab/.hidden-fixture"); CHECK(f.is_open()); f << fixture_payload; f.close(); CHECK(!f.fail()); verify_bytes("/tmp/lab/.hidden-fixture",fixture_payload,sizeof(fixture_payload)-1);
std::cout << "CASE_OK hidden_file\n";
}
