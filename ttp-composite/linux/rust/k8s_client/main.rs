//! TTP composite: k8s_client
//!
//! Rule under test
//!   Name:     Kubernetes Client Tool Launched in Container
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: Execution of a process named docker, kubectl or crictl inside a
//!             container.
//!
//! Behavior
//!   1. Execute /usr/bin/docker --version.

fn main() {
if !coverage_suite::begin("k8s_client") {return;}
let mut cmd = std::process::Command::new("/usr/bin/docker");
cmd.args(["--version"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert!(out.stdout.starts_with("Docker version ".as_bytes()));
println!("CASE_OK k8s_client");
}
