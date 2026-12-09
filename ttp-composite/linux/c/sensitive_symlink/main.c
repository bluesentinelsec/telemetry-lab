/*
 * TTP composite: sensitive_symlink
 *
 * Rule under test
 *   Name:     Create Symlink Over Sensitive Files
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A symbolic link is created pointing at one of a curated set of
 *             sensitive files or directories (such as /etc/shadow).
 *
 * Behavior
 *   1. Create a symbolic link at /tmp/lab/link pointing to /etc/shadow, then
 *      remove it.
 */

#include "../internal/common.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"sensitive_symlink")) return 0;
    CHECK(symlink("/etc/shadow","/tmp/lab/link") == 0);
    char buf[64]={0}; CHECK(readlink("/tmp/lab/link",buf,sizeof(buf)-1) == 11);
    CHECK(!strcmp(buf,"/etc/shadow")); CHECK(unlink("/tmp/lab/link") == 0);
    printf("CASE_OK sensitive_symlink\n");
    return 0;
}
