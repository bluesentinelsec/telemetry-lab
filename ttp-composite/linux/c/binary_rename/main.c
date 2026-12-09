/*
 * TTP composite: binary_rename
 *
 * Rule under test
 *   Name:     Modify binary dirs
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A rename or removal of a file under a system binary directory
 *             such as /usr/bin, by a process that is not a package manager.
 *
 * Behavior
 *   1. Rename /usr/bin/lab_old to /usr/bin/lab_new.
 *   2. Read back /usr/bin/lab_new.
 *
 * Remarks
 *   Relies on the fixture file /usr/bin/lab_old prepared by the harness.
 */

#include "../internal/file_io.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"binary_rename")) return 0;
    CHECK(rename("/usr/bin/lab_old","/usr/bin/lab_new") == 0);
    CHECK(access("/usr/bin/lab_old",F_OK) == -1 && errno == ENOENT); file_read("/usr/bin/lab_new");
    printf("CASE_OK binary_rename\n");
    return 0;
}
