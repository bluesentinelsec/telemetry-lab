//! TTP composite: npm_network_tool
//!
//! Rule under test
//!   Name:     Network Tool Executed During NPM Package Install
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: Execution of a network tool inside a container that has an npm,
//!             yarn, pnpm or bun package manager among its process ancestors.
//!
//! Behavior
//!   1. Execute /usr/bin/ncat --recv-only 198.18.0.1 4445 and read the fixture
//!      payload it prints.
//!
//! Remarks
//!   The npm ancestry required by the rule is provided by the harness, which
//!   launches this binary through a local npm package lifecycle; the program
//!   itself only runs ncat. Relies on a fixture peer at 198.18.0.1:4445.

fn main() {
if !coverage_suite::begin("npm_network_tool") {return;}
let mut cmd = std::process::Command::new("/usr/bin/ncat");
cmd.args(["--recv-only", "198.18.0.1", "4445"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "telemetry-lab-fixture\n".as_bytes());
println!("CASE_OK npm_network_tool");
}
