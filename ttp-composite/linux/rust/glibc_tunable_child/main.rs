//! TTP composite: glibc_tunable_child
//!
//! Rule under test
//!   Name:     Potential Local Privilege Escalation via Environment Variables
//!             Misuse
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A process spawned with the GLIBC_TUNABLES environment variable
//!             present in its environment.
//!
//! Behavior
//!   1. Execute /opt/coverage/helper with the environment variable
//!      GLIBC_TUNABLES=glibc.malloc.trim_threshold=131072 set, and read its
//!      output.
//!
//! Remarks
//!   Exercises only the environment-variable predicate, not the glibc CVE.

use coverage_suite as fixture;
fn main() {if !fixture::begin("glibc_tunable_child") {return;}
let out = std::process::Command::new("/opt/coverage/helper").args([] as [&str; 0]).env("GLIBC_TUNABLES","glibc.malloc.trim_threshold=131072").output().unwrap();
 assert!(out.status.success()); assert_eq!(out.stdout, "HELPER_OK\n".as_bytes());
println!("CASE_OK glibc_tunable_child");
}
