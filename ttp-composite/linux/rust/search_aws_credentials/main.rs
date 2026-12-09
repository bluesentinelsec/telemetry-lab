//! TTP composite: search_aws_credentials
//!
//! Rule under test
//!   Name:     Find AWS Credentials
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A grep process is launched with an argument containing an AWS
//!             credential token such as aws_access_key_id.
//!
//! Behavior
//!   1. Execute /usr/bin/grep with arguments aws_access_key_id and
//!      /tmp/lab/aws-search.
//!
//! Remarks
//!   /tmp/lab/aws-search is a synthetic credential fixture staged by the
//!   harness.

use coverage_suite as fixture;
fn main() {if !fixture::begin("search_aws_credentials") {return;}
let out = std::process::Command::new("/usr/bin/grep").args(["aws_access_key_id", "/tmp/lab/aws-search"]).output().unwrap();
 assert!(out.status.success()); assert_eq!(out.stdout, "aws_access_key_id=telemetry-lab\n".as_bytes());
println!("CASE_OK search_aws_credentials");
}
