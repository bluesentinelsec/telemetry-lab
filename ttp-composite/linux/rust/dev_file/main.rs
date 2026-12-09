//! TTP composite: dev_file
//!
//! Rule under test
//!   Name:     Create files below dev
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A regular file created directly under /dev (creat, or open with
//!             O_CREAT) by a process that is not a known device-management
//!             binary.
//!
//! Behavior
//!   1. Create and write the fixture payload to /dev/lab_fixture.

fn main() {
    if !coverage_suite::begin("dev_file") {
        return;
    }
    coverage_suite::write_file("/dev/lab_fixture");
    println!("CASE_OK dev_file");
}
