//! TTP composite: shell_config_write
//!
//! Rule under test
//!   Name:     Modify Shell Configuration File
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A non-shell program opens a shell configuration file (such as
//!             /root/.bashrc) for writing.
//!
//! Behavior
//!   1. Open /root/.bashrc for writing and write the payload bytes.

fn main() {
    if !coverage_suite::begin("shell_config_write") {
        return;
    }
    coverage_suite::write_file("/root/.bashrc");
    println!("CASE_OK shell_config_write");
}
