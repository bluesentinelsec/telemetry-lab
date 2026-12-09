//! TTP composite: remote_copy
//!
//! Rule under test
//!   Name:     Launch Remote File Copy Tools in Container
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: Execution of a remote file-copy tool (rsync, scp, sftp or dcp)
//!             inside a container.
//!
//! Behavior
//!   1. Execute /usr/bin/rsync --port=1873 rsync://198.18.0.1/fixture/payload
//!      /tmp/lab/transferred and verify the transferred content.
//!
//! Remarks
//!   Relies on a fixture rsync daemon at 198.18.0.1:1873.

fn main() {
if !coverage_suite::begin("remote_copy") {return;}
let mut cmd = std::process::Command::new("/usr/bin/rsync");
cmd.args(["--port=1873", "rsync://198.18.0.1/fixture/payload", "/tmp/lab/transferred"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "".as_bytes());
assert_eq!(std::fs::read("/tmp/lab/transferred").unwrap(), "telemetry-lab-fixture\n".as_bytes());
println!("CASE_OK remote_copy");
}
