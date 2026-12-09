/*
 * TTP composite: namespace_setns
 *
 * Rule under test
 *   Name:     Change thread namespace
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A setns syscall by a named process (changing its namespace),
 *             outside the known container-runtime and orchestration tools.
 *
 * Behavior
 *   1. Open the prepared network-namespace file /tmp/lab/netns.
 *   2. Call setns on that descriptor with CLONE_NEWNET to join the namespace.
 *
 * Remarks
 *   Depends on a namespace file bind-mounted at /tmp/lab/netns and on
 *   CAP_SYS_ADMIN, both provided by the harness for this case.
 */

#include "../internal/common.hpp"
#include <sched.h>

int main(int argc,char **argv) {
    if (!fixture_begin(argc,argv,"namespace_setns")) return 0;
    struct stat before, after, target; CHECK(stat("/proc/thread-self/ns/net",&before)==0);
    int fd=open("/tmp/lab/netns",O_RDONLY); CHECK(fd>=0 && fstat(fd,&target)==0);
    CHECK(before.st_ino!=target.st_ino); CHECK(setns(fd,CLONE_NEWNET)==0);
    CHECK(stat("/proc/thread-self/ns/net",&after)==0 && after.st_ino==target.st_ino); CHECK(close(fd)==0);
    std::cout << "CASE_OK namespace_setns\n";
    return 0;
}
