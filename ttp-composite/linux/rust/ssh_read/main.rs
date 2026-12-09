//! TTP composite: ssh_read
//!
//! Rule under test
//!   Name:     Read ssh information
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A non-ssh program opens a file or directory under a user's .ssh
//!             directory (including /root/.ssh) for reading.
//!
//! Behavior
//!   1. Open /root/.ssh/lab_key for reading and read its contents.
//!
//! Remarks
//!   /root/.ssh/lab_key is a harness-prepared fixture.

fn main() {
    if !coverage_suite::begin("ssh_read") {
        return;
    }
    coverage_suite::read_file("/root/.ssh/lab_key");
    println!("CASE_OK ssh_read");
}
