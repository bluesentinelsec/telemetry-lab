//! TTP composite: binary_mkdir
//!
//! Rule under test
//!   Name:     Mkdir binary dirs
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A mkdir creating a directory under a system binary directory
//!             such as /usr/bin, by a process that is not a package manager.
//!
//! Behavior
//!   1. Create the directory /usr/bin/lab_directory.
//!   2. Remove the directory /usr/bin/lab_directory.

fn main() {
    if !coverage_suite::begin("binary_mkdir") {
        return;
    }
    coverage_suite::directory("/usr/bin/lab_directory");
    assert!(std::fs::metadata("/usr/bin/lab_directory")
        .unwrap()
        .is_dir());
    std::fs::remove_dir("/usr/bin/lab_directory").unwrap();
    println!("CASE_OK binary_mkdir");
}
