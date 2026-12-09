//! TTP composite: shell_config_read
//!
//! Rule under test
//!   Name:     Read Shell Configuration File
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A non-shell program opens a shell configuration file (such as
//!             /root/.bashrc) for reading.
//!
//! Behavior
//!   1. Open /root/.bashrc for reading and verify its contents.
//!
//! Remarks
//!   /root/.bashrc is a harness-prepared fixture.

fn main(){if !coverage_suite::begin("shell_config_read"){return;}
coverage_suite::read_file("/root/.bashrc");
println!("CASE_OK shell_config_read");}
