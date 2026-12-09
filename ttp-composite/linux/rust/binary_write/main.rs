//! TTP composite: binary_write
//!
//! Rule under test
//!   Name:     Write below binary dir
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A file under a system binary directory such as /usr/bin opened
//!             for writing, by a process that is not a package manager.
//!
//! Behavior
//!   1. Create and write the fixture payload to /usr/bin/lab_fixture.

fn main() {
    if !coverage_suite::begin("binary_write") {
        return;
    }
    coverage_suite::write_file("/usr/bin/lab_fixture");
    println!("CASE_OK binary_write");
}
