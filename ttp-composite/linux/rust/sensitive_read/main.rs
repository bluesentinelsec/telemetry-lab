//! TTP composite: sensitive_read
//!
//! Rule under test
//!   Name:     Read sensitive file untrusted
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A process that is not on the trusted-reader allowlist opens a
//!             sensitive file (such as /etc/shadow) for reading.
//!
//! Behavior
//!   1. Open /etc/shadow for reading and read its contents.
//!
//! Remarks
//!   /etc/shadow is a harness-prepared fixture.

fn main() {
    if !coverage_suite::begin("sensitive_read") {
        return;
    }
    coverage_suite::read_file("/etc/shadow");
    println!("CASE_OK sensitive_read");
}
