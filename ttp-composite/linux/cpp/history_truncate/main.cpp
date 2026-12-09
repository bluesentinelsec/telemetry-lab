/*
 * TTP composite: history_truncate
 *
 * Rule under test
 *   Name:     Delete or rename shell history
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A shell history file being deleted, renamed, or truncated, by a
 *             process that is not a docker binary.
 *
 * Behavior
 *   1. Open /root/.bash_history for writing with truncation, emptying it.
 *
 * Remarks
 *   Relies on the fixture history file /root/.bash_history prepared by the
 *   harness.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"history_truncate")) return 0;
    truncate_file("/root/.bash_history");
    std::cout << "CASE_OK history_truncate\n";
    return 0;
}
