//! TTP composite: protected_shell
//!
//! Rule under test
//!   Name:     Run shell untrusted
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A shell process spawned below (descended from) a non-shell
//!             application such as a web, database or mail server.
//!
//! Behavior
//!   1. Execute /bin/sh -c "printf 'SHELL_OK\n'".
//!
//! Remarks
//!   The untrusted ancestry the rule requires is supplied by the harness, which
//!   launches this binary as a CGI executable under a real web server; the
//!   program itself only spawns /bin/sh.

fn main() {
if !coverage_suite::begin("protected_shell") {return;}
let mut cmd = std::process::Command::new("/bin/sh");
cmd.args(["-c", "printf 'SHELL_OK\\n'"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "SHELL_OK\n".as_bytes());
println!("CASE_OK protected_shell");
}
