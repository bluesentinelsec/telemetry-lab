/*
 * TTP composite: namespace_unshare_denied
 *
 * Rule under test
 *   Name:     Change namespace privileges via unshare
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: An unshare syscall by a process inside a container whose
 *             permitted capabilities do not include CAP_SYS_ADMIN.
 *
 * Behavior
 *   1. Call unshare with CLONE_NEWNET.
 *
 * Remarks
 *   The unshare call is expected to fail with EPERM; the rule matches the
 *   unshare syscall event itself, not a successful namespace change.
 */

#include "../internal/common.hpp"
#include <sched.h>

int main(int argc,char **argv) {
    if (!fixture_begin(argc,argv,"namespace_unshare_denied")) return 0;
    struct stat before, after; CHECK(stat("/proc/thread-self/ns/net",&before)==0);
    errno=0; CHECK(unshare(CLONE_NEWNET)==-1 && errno==EPERM); CHECK(stat("/proc/thread-self/ns/net",&after)==0 && before.st_ino==after.st_ino);
    std::cout << "CASE_OK namespace_unshare_denied\n";
    return 0;
}
