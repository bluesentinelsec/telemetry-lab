/*
 * TTP composite: traversal_read
 *
 * Rule under test
 *   Name:     Directory traversal monitored file read
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A monitored file (such as one under /etc, a .ssh directory, or
 *             id_rsa) is opened for reading through a path containing at least
 *             two "../" traversal components, by a process whose parent is not
 *             a shell.
 *
 * Behavior
 *   1. Open /tmp/lab/../../etc/shadow for reading, preserving the traversal
 *      components in the path, and read its contents.
 *
 * Remarks
 *   The raw path keeps both "./" components so the rule's traversal predicate
 *   matches; /etc/shadow is a harness-prepared fixture.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"traversal_read")) return 0;
    file_read("/tmp/lab/../../etc/shadow");
    std::cout << "CASE_OK traversal_read\n";
    return 0;
}
