//! TTP composite: ingress_copy
//!
//! Rule under test
//!   Name:     Launch Ingress Remote File Copy Tools in Container
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A remote file-copy tool being spawned inside a container: wget,
//!             or curl invoked with an output flag such as -o or -O.
//!
//! Behavior
//!   1. Execute /usr/bin/curl with -fsS --noproxy * to download
//!      http://198.18.0.1:18080/fixture to /tmp/lab/downloaded.
//!
//! Remarks
//!   The target is an isolated HTTP fixture served by the harness.

fn main() {
if !coverage_suite::begin("ingress_copy") {return;}
let mut cmd = std::process::Command::new("/usr/bin/curl");
cmd.args(["-fsS", "--noproxy", "*", "http://198.18.0.1:18080/fixture", "-o", "/tmp/lab/downloaded"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "".as_bytes());
assert_eq!(std::fs::read("/tmp/lab/downloaded").unwrap(), "telemetry-lab-fixture\n".as_bytes());
println!("CASE_OK ingress_copy");
}
