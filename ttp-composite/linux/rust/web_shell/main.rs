//! TTP composite: web_shell
//!
//! Rule under test
//!   Name:     Web Server Spawned Shell
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A web-server process spawns a shell (sh, bash, etc.), excluding
//!             command lines beginning "sh -c /usr/bin" or containing
//!             healthcheck.
//!
//! Behavior
//!   1. Execute /bin/sh -c "printf 'SHELL_OK\n'" and read its output.
//!
//! Remarks
//!   The program runs as an Apache CGI executable, so its parent is the web
//!   server.

fn main() {
if !coverage_suite::begin("web_shell") {return;}
let mut cmd = std::process::Command::new("/bin/sh");
cmd.args(["-c", "printf 'SHELL_OK\\n'"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "SHELL_OK\n".as_bytes());
println!("CASE_OK web_shell");
}
