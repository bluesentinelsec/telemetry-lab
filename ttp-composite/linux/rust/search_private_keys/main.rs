//! TTP composite: search_private_keys
//!
//! Rule under test
//!   Name:     Search Private Keys or Passwords
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A grep process is launched with an argument containing a
//!             private-key or password marker such as BEGIN PRIVATE.
//!
//! Behavior
//!   1. Execute /usr/bin/grep with arguments "BEGIN PRIVATE" and
//!      /tmp/lab/key-search.
//!
//! Remarks
//!   /tmp/lab/key-search is a synthetic text fixture staged by the harness.

use coverage_suite as fixture;
fn main() {if !fixture::begin("search_private_keys") {return;}
let out = std::process::Command::new("/usr/bin/grep").args(["BEGIN PRIVATE", "/tmp/lab/key-search"]).output().unwrap();
 assert!(out.status.success()); assert_eq!(out.stdout, "BEGIN PRIVATE KEY telemetry-lab\n".as_bytes());
println!("CASE_OK search_private_keys");
}
