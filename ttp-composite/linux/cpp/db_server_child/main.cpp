// Target rule: DB program spawned process
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"db_server_child")) return 0;
    /* Runs as a database server (a runtime-staged copy named mysqld) and starts a child. */
    const char *args[] = {"helper", nullptr};
    run_helper("/opt/coverage/helper", args);
    std::cout << "CASE_OK db_server_child\n";
    return 0;
}
