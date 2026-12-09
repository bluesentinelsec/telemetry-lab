//! TTP composite: etc_write
//!
//! Rule under test
//!   Name:     Write below etc
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A file directly below /etc opened for writing, outside the
//!             stock-excluded paths.
//!
//! Behavior
//!   1. Create and write the fixture payload to /etc/lab_fixture.

fn main() {
    if !coverage_suite::begin("etc_write") {
        return;
    }
    coverage_suite::write_file("/etc/lab_fixture");
    println!("CASE_OK etc_write");
}
