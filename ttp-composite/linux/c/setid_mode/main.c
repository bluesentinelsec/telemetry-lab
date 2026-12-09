/*
 * TTP composite: setid_mode
 *
 * Rule under test
 *   Name:     Set Setuid or Setgid bit
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A chmod sets the setuid or setgid bit on a file.
 *
 * Behavior
 *   1. Open /tmp/lab/mode for writing and write the payload bytes.
 *   2. Chmod /tmp/lab/mode to mode 0600 with the setuid bit set.
 */

#include "../internal/file_io.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"setid_mode")) return 0;
    file_write("/tmp/lab/mode"); CHECK(chmod("/tmp/lab/mode",S_ISUID|0600) == 0);
    struct stat st; CHECK(stat("/tmp/lab/mode",&st) == 0 && (st.st_mode&S_ISUID));
    printf("CASE_OK setid_mode\n");
    return 0;
}
