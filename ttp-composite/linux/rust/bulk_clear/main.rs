//! TTP composite: bulk_clear
//!
//! Rule under test
//!   Name:     Remove Bulk Data from Disk
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A process named shred, mkfs, or mke2fs being spawned.
//!
//! Behavior
//!   1. Execute /usr/bin/shred with -n 0 -z -s 64 against
//!      /tmp/lab/shred-target, overwriting the 64-byte file with zeros.

fn main() {
if !coverage_suite::begin("bulk_clear") {return;}
let mut cmd = std::process::Command::new("/usr/bin/shred");
cmd.args(["-n", "0", "-z", "-s", "64", "/tmp/lab/shred-target"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "".as_bytes());
assert_eq!(std::fs::read("/tmp/lab/shred-target").unwrap(), "\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0".as_bytes());
println!("CASE_OK bulk_clear");
}
