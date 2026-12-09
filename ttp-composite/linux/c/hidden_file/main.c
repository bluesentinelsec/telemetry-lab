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

#include "../internal/common.h"
#include "../internal/utility.h"
int main(int argc,char **argv) {
if (!fixture_begin(argc,argv,"hidden_file")) return 0;
int fd=open("/tmp/lab/.hidden-fixture",O_WRONLY|O_CREAT|O_EXCL,0600); CHECK(fd>=0); write_all(fd,fixture_payload,sizeof(fixture_payload)-1); CHECK(close(fd)==0); verify_bytes("/tmp/lab/.hidden-fixture",fixture_payload,sizeof(fixture_payload)-1);
printf("CASE_OK hidden_file\n");
}
