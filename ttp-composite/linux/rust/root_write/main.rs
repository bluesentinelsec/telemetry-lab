//! TTP composite: root_write
//!
//! Rule under test
//!   Name:     Write below root
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A process opens a file directly under / or /root for writing,
//!             outside a set of known-benign root paths.
//!
//! Behavior
//!   1. Open /root/lab_fixture for writing and write the payload bytes.

fn main() {
    if !coverage_suite::begin("root_write") {
        return;
    }
    coverage_suite::write_file("/root/lab_fixture");
    println!("CASE_OK root_write");
}
