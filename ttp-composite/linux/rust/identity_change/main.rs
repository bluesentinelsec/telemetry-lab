//! TTP composite: identity_change
//!
//! Rule under test
//!   Name:     Non sudo setuid
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A setuid system call changing to a non-root user, by a process
//!             whose user is not root and which is not a recognized
//!             privilege-management binary such as sudo or su; inside a
//!             container the acting user must be a known user.
//!
//! Behavior
//!   1. Call setuid(2000), changing the process user id from 0 to 2000.
//!   2. Confirm the resulting real and effective user ids are 2000.

fn main(){if !coverage_suite::begin("identity_change"){return;}
unsafe { assert_eq!(libc::getuid(),0); assert_eq!(libc::setuid(2000),0); assert_eq!(libc::getuid(),2000); assert_eq!(libc::geteuid(),2000); }
println!("CASE_OK identity_change");}
