/*
 * TTP composite: db_server_child
 *
 * Rule under test
 *   Name:     DB program spawned process
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A process spawned whose parent process is a database-server
 *             binary (mysqld, postgres, or sqlplus) and which is not itself
 *             one of those binaries.
 *
 * Behavior
 *   1. Execute /opt/coverage/helper as a child process and read its output.
 *
 * Remarks
 *   The program runs as a copy named mysqld staged by the harness, so the
 *   child's parent process name matches the database-server list.
 */

#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"db_server_child")) return 0;
    /* Runs as a database server (a runtime-staged copy named mysqld) and starts a child. */
    const char *args[] = {"helper", nullptr};
    run_helper("/opt/coverage/helper", args);
    std::cout << "CASE_OK db_server_child\n";
    return 0;
}
