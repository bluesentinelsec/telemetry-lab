//! TTP composite: web_child
//!
//! Rule under test
//!   Name:     Web Server Spawned Suspicious Child Process
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A web-server process spawns a child process whose name is in the
//!             suspicious-child list (curl, wget, nc, python, etc.) and is not
//!             a shell.
//!
//! Behavior
//!   1. Execute /usr/bin/curl -fsS --noproxy * http://198.18.0.1:18080/fixture
//!      and read the response.
//!
//! Remarks
//!   The program runs as an Apache CGI executable, so its parent is the web
//!   server; relies on a harness HTTP fixture service at 198.18.0.1:18080.

fn main() {
if !coverage_suite::begin("web_child") {return;}
let mut cmd = std::process::Command::new("/usr/bin/curl");
cmd.args(["-fsS", "--noproxy", "*", "http://198.18.0.1:18080/fixture"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "telemetry-lab-fixture\n".as_bytes());
println!("CASE_OK web_child");
}
