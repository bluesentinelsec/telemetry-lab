/*
 * TTP composite: log_truncate
 *
 * Rule under test
 *   Name:     Clear Log Activities
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: Opening a file under /var/log (or a known log filename) for
 *             writing with the O_TRUNC flag.
 *
 * Behavior
 *   1. Open /var/log/lab.log with O_WRONLY and O_TRUNC, then close it.
 *
 * Remarks
 *   The file is opened with O_TRUNC but not O_CREAT, so /var/log/lab.log must
 *   be staged by the harness beforehand.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"log_truncate")) return 0;
    truncate_file("/var/log/lab.log");
    std::cout << "CASE_OK log_truncate\n";
    return 0;
}
