/*
 * TTP composite: executable_create
 *
 * Rule under test
 *   Name:     Container Drift Detected (open+create)
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A file created inside a container (open/openat/creat with
 *             O_CREAT) with execute permission, detected as an open-for-exec
 *             create, succeeding.
 *
 * Behavior
 *   1. Create /tmp/lab/executable-new with open(O_CREAT|O_EXCL) and mode 0700.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc,char **argv) {
if (!fixture_begin(argc,argv,"executable_create")) return 0;
umask(0); int fd=open("/tmp/lab/executable-new",O_WRONLY|O_CREAT|O_EXCL,0700); CHECK(fd>=0); CHECK(close(fd)==0); struct stat st; CHECK(stat("/tmp/lab/executable-new",&st)==0); CHECK((st.st_mode&0777)==0700);
std::cout << "CASE_OK executable_create\n";
}
