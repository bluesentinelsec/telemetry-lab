//! TTP composite: executable_create
//!
//! Rule under test
//!   Name:     Container Drift Detected (open+create)
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A file created inside a container (open/openat/creat with
//!             O_CREAT) with execute permission, detected as an open-for-exec
//!             create, succeeding.
//!
//! Behavior
//!   1. Create /tmp/lab/executable-new with open(O_CREAT|O_EXCL) and mode 0700.

use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
fn main(){if !coverage_suite::begin("executable_create"){return;}
drop(std::fs::OpenOptions::new().write(true).create_new(true).mode(0o700).open("/tmp/lab/executable-new").unwrap());
assert_eq!(std::fs::metadata("/tmp/lab/executable-new").unwrap().permissions().mode()&0o777,0o700);
println!("CASE_OK executable_create");}
