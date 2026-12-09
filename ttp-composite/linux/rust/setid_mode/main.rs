//! TTP composite: setid_mode
//!
//! Rule under test
//!   Name:     Set Setuid or Setgid bit
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A chmod sets the setuid or setgid bit on a file.
//!
//! Behavior
//!   1. Open /tmp/lab/mode for writing and write the payload bytes.
//!   2. Chmod /tmp/lab/mode to mode 0600 with the setuid bit set.

fn main() {
    if !coverage_suite::begin("setid_mode") {
        return;
    }
    use std::os::unix::fs::PermissionsExt;
    coverage_suite::write_file("/tmp/lab/mode");
    std::fs::set_permissions("/tmp/lab/mode", std::fs::Permissions::from_mode(0o4600)).unwrap();
    assert_ne!(
        std::fs::metadata("/tmp/lab/mode")
            .unwrap()
            .permissions()
            .mode()
            & 0o4000,
        0
    );
    println!("CASE_OK setid_mode");
}
