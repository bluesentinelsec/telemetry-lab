//! TTP composite: decode_base64
//!
//! Rule under test
//!   Name:     Decoding Payload in Container
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A process spawned inside a container whose command line runs
//!             base64 with a decode flag (--decode or -d).
//!
//! Behavior
//!   1. Execute /usr/bin/base64 --decode against /tmp/lab/encoded and read the
//!      decoded output.

use coverage_suite as fixture;
fn main() {if !fixture::begin("decode_base64") {return;}
let out = std::process::Command::new("/usr/bin/base64").args(["--decode", "/tmp/lab/encoded"]).output().unwrap();
 assert!(out.status.success()); assert_eq!(out.stdout, "telemetry-lab-fixture\n".as_bytes());
println!("CASE_OK decode_base64");
}
