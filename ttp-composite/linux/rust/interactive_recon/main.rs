//! TTP composite: interactive_recon
//!
//! Rule under test
//!   Name:     Basic Interactive Reconnaissance
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A reconnaissance command (w, whoami, id, who, or uname) being
//!             spawned with a controlling terminal and as its process-group
//!             leader.
//!
//! Behavior
//!   1. Execute /usr/bin/script -q -e -c 'exec /usr/bin/id -u' /dev/null, which
//!      runs /usr/bin/id -u under a pseudo-terminal.
//!
//! Remarks
//!   The id command runs with a controlling terminal and as process-group
//!   leader because script allocates a pseudo-terminal; the rule requires both.

fn main() {
if !coverage_suite::begin("interactive_recon") {return;}
let mut cmd = std::process::Command::new("/usr/bin/script");
cmd.args(["-q", "-e", "-c", "exec /usr/bin/id -u", "/dev/null"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "0\r\n".as_bytes());
println!("CASE_OK interactive_recon");
}
