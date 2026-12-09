//! TTP composite: authorized_keys
//!
//! Rule under test
//!   Name:     Adding ssh keys to authorized_keys
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A process writing to a file named authorized_keys under a user's
//!             .ssh directory or under /root/.ssh, when the process is not a
//!             known ssh binary.
//!
//! Behavior
//!   1. Create and write the fixture payload to /root/.ssh/authorized_keys.

fn main() {
    if !coverage_suite::begin("authorized_keys") {
        return;
    }
    coverage_suite::write_file("/root/.ssh/authorized_keys");
    println!("CASE_OK authorized_keys");
}
