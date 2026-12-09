//! TTP composite: proxy_environment
//!
//! Rule under test
//!   Name:     Program run with disallowed http proxy env
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: Execution of curl or wget with an HTTP_PROXY environment
//!             variable set.
//!
//! Behavior
//!   1. Execute /usr/bin/curl -fsS --noproxy "*"
//!      http://198.18.0.1:18080/fixture with the HTTP_PROXY environment
//!      variable set to http://198.18.0.1:18081.
//!
//! Remarks
//!   HTTP_PROXY is set only to satisfy the rule; curl is passed --noproxy "*",
//!   so the actual request goes directly to the fixture at 198.18.0.1:18080 and
//!   the proxy is never used.

fn main() {
if !coverage_suite::begin("proxy_environment") {return;}
let mut cmd = std::process::Command::new("/usr/bin/curl");
cmd.args(["-fsS", "--noproxy", "*", "http://198.18.0.1:18080/fixture"]);
cmd.env("HTTP_PROXY", "http://198.18.0.1:18081");
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "telemetry-lab-fixture\n".as_bytes());
println!("CASE_OK proxy_environment");
}
