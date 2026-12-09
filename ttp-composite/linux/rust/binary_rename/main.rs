//! TTP composite: binary_rename
//!
//! Rule under test
//!   Name:     Modify binary dirs
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A rename or removal of a file under a system binary directory
//!             such as /usr/bin, by a process that is not a package manager.
//!
//! Behavior
//!   1. Rename /usr/bin/lab_old to /usr/bin/lab_new.
//!   2. Read back /usr/bin/lab_new.
//!
//! Remarks
//!   Relies on the fixture file /usr/bin/lab_old prepared by the harness.

fn main() {
    if !coverage_suite::begin("binary_rename") {
        return;
    }
    std::fs::rename("/usr/bin/lab_old", "/usr/bin/lab_new").unwrap();
    assert!(!std::path::Path::new("/usr/bin/lab_old").exists());
    coverage_suite::read_file("/usr/bin/lab_new");
    println!("CASE_OK binary_rename");
}
