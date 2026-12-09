//! TTP composite: network_tool
//!
//! Rule under test
//!   Name:     Launch Suspicious Network Tool in Container
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: Execution of a suspicious network tool (nc, ncat, nmap, socat,
//!             tcpdump, telnet, etc.) inside a container.
//!
//! Behavior
//!   1. Execute /usr/bin/ncat --recv-only 198.18.0.1 4445 and read the fixture
//!      payload it prints.
//!
//! Remarks
//!   Relies on a fixture peer at 198.18.0.1:4445 serving the payload.

fn main() {
if !coverage_suite::begin("network_tool") {return;}
let mut cmd = std::process::Command::new("/usr/bin/ncat");
cmd.args(["--recv-only", "198.18.0.1", "4445"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "telemetry-lab-fixture\n".as_bytes());
println!("CASE_OK network_tool");
}
