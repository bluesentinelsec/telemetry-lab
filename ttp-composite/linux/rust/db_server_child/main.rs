// Target rule: DB program spawned process
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("db_server_child") {
        return;
    }
    // Runs as a database server (a runtime-staged copy named mysqld) and starts a child.
    coverage_suite::run_helper("/opt/coverage/helper", &["helper"]);
    println!("CASE_OK db_server_child");
}
