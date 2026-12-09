//! TTP composite: executable_chmod
//!
//! Rule under test
//!   Name:     Container Drift Detected (chmod)
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A chmod inside a container that adds an execute bit (owner,
//!             group, or other) to a file and succeeds.
//!
//! Behavior
//!   1. Change the mode of /tmp/lab/executable-mode to 0700, adding the
//!      owner-execute bit.
//!
//! Remarks
//!   Relies on the fixture file prepared by the harness.

use std::os::unix::fs::{PermissionsExt};
fn main(){if !coverage_suite::begin("executable_chmod"){return;}
std::fs::set_permissions("/tmp/lab/executable-mode",std::fs::Permissions::from_mode(0o700)).unwrap();
assert_eq!(std::fs::metadata("/tmp/lab/executable-mode").unwrap().permissions().mode()&0o777,0o700);
println!("CASE_OK executable_chmod");}
