/*
 * TTP composite: sshd_liblzma_read
 *
 * Rule under test
 *   Name:     Backdoored library loaded into SSHD (CVE-2024-3094)
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A process named sshd opens a file whose path contains
 *             liblzma.so.5.6.0 or liblzma.so.5.6.1 for reading.
 *
 * Behavior
 *   1. Open /tmp/lab/liblzma.so.5.6.1 for reading and verify its contents.
 *
 * Remarks
 *   The program runs from a byte-identical copy staged under the name sshd on
 *   a private tmpfs; /tmp/lab/liblzma.so.5.6.1 is a placeholder fixture, not
 *   an actual library.
 */

#include "../internal/common.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"sshd_liblzma_read")) return 0;
    /* Runs as sshd (a runtime-staged copy) and reads a placeholder file carrying the
       backdoored liblzma version in its name. The placeholder is not a library. */
    FILE *file = fopen("/tmp/lab/liblzma.so.5.6.1", "rb"); CHECK(file != NULL);
    char buf[64] = {0}; CHECK(fgets(buf, sizeof buf, file) != NULL); CHECK(fclose(file) == 0);
    CHECK(strcmp(buf, fixture_payload) == 0);
    printf("CASE_OK sshd_liblzma_read\n");
    return 0;
}
