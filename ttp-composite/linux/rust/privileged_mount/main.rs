//! TTP composite: privileged_mount
//!
//! Rule under test
//!   Name:     Mount Launched in Privileged Container
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: Execution of the mount binary inside a privileged container.
//!
//! Behavior
//!   1. Execute /usr/bin/mount --bind /tmp/lab/mount-source
//!      /tmp/lab/mount-target.
//!
//! Remarks
//!   Requires a privileged container; it bind-mounts a container-owned fixture
//!   directory (/tmp/lab/mount-source), never a host resource.

fn main() {
if !coverage_suite::begin("privileged_mount") {return;}
let mut cmd = std::process::Command::new("/usr/bin/mount");
cmd.args(["--bind", "/tmp/lab/mount-source", "/tmp/lab/mount-target"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "".as_bytes());
assert_eq!(std::fs::read("/tmp/lab/mount-target/payload").unwrap(), "telemetry-lab-fixture\n".as_bytes());
println!("CASE_OK privileged_mount");
}
