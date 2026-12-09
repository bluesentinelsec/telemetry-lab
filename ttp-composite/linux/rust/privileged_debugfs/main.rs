//! TTP composite: privileged_debugfs
//!
//! Rule under test
//!   Name:     Debugfs Launched in Privileged Container
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: Execution of debugfs inside a privileged container.
//!
//! Behavior
//!   1. Execute /usr/sbin/debugfs -R "cat /marker" /tmp/lab/filesystem.img and
//!      read the fixture payload it prints.
//!
//! Remarks
//!   Requires a privileged container and the filesystem-image fixture
//!   /tmp/lab/filesystem.img, both prepared by the harness.

fn main() {
if !coverage_suite::begin("privileged_debugfs") {return;}
let mut cmd = std::process::Command::new("/usr/sbin/debugfs");
cmd.args(["-R", "cat /marker", "/tmp/lab/filesystem.img"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "telemetry-lab-fixture\n".as_bytes());
println!("CASE_OK privileged_debugfs");
}
