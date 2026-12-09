//! TTP composite: proc_environ
//!
//! Rule under test
//!   Name:     Read environment variable from /proc files
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: Opening a /proc/<pid>/environ file for reading by a process
//!             inside a container.
//!
//! Behavior
//!   1. Open /proc/self/environ and read it, confirming it contains
//!      TELEMETRY_LAB_FIXTURE=1.

fn main() {
    if !coverage_suite::begin("proc_environ") {
        return;
    }
    let data = std::fs::read("/proc/self/environ").unwrap();
    assert!(data
        .split(|b| *b == 0)
        .any(|v| v == b"TELEMETRY_LAB_FIXTURE=1"));
    println!("CASE_OK proc_environ");
}
