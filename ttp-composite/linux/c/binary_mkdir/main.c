/*
 * TTP composite: binary_mkdir
 *
 * Rule under test
 *   Name:     Mkdir binary dirs
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A mkdir creating a directory under a system binary directory
 *             such as /usr/bin, by a process that is not a package manager.
 *
 * Behavior
 *   1. Create the directory /usr/bin/lab_directory.
 *   2. Remove the directory /usr/bin/lab_directory.
 */

#include "../internal/common.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"binary_mkdir")) return 0;
    CHECK(mkdir("/usr/bin/lab_directory",0700) == 0);
    struct stat st; CHECK(stat("/usr/bin/lab_directory",&st) == 0 && S_ISDIR(st.st_mode));
    CHECK(rmdir("/usr/bin/lab_directory") == 0);
    printf("CASE_OK binary_mkdir\n");
    return 0;
}
