//! TTP composite: metadata_ec2
//!
//! Rule under test
//!   Name:     Contact EC2 Instance Metadata Service From Container
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: An outbound connection from a process inside a container to the
//!             EC2 instance metadata address 169.254.169.254.
//!
//! Behavior
//!   1. Bind a TCP listener on 169.254.169.254:80 and connect to it, exchanging
//!      the fixture payload in both directions.
//!
//! Remarks
//!   The 169.254.169.254 endpoint is the program's own in-container listener;
//!   no real EC2 metadata service is contacted.

fn main() {
    if !coverage_suite::begin("metadata_ec2") {
        return;
    }
    coverage_suite::metadata_exchange();
    println!("CASE_OK metadata_ec2");
}
