//! TTP composite: repository_write
//!
//! Rule under test
//!   Name:     Update Package Repository
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A non-package-manager process opens a package-repository
//!             configuration file (such as one under /etc/apt/sources.list.d/)
//!             for writing.
//!
//! Behavior
//!   1. Open /etc/apt/sources.list.d/lab.list for writing and write the payload
//!      bytes.

fn main() {
    if !coverage_suite::begin("repository_write") {
        return;
    }
    coverage_suite::write_file("/etc/apt/sources.list.d/lab.list");
    println!("CASE_OK repository_write");
}
