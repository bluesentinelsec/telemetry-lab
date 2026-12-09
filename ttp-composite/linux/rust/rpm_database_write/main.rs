//! TTP composite: rpm_database_write
//!
//! Rule under test
//!   Name:     Write below rpm database
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A non-rpm process opens a file whose path starts with
//!             /var/lib/rpm for writing.
//!
//! Behavior
//!   1. Open /var/lib/rpm/telemetry-lab-fixture for writing and write the
//!      payload bytes.
//!
//! Remarks
//!   /var/lib/rpm is created by the harness before the run (the image is
//!   Debian-based).

use coverage_suite as fixture;
fn main() {if !fixture::begin("rpm_database_write") {return;}
fixture::write_file("/var/lib/rpm/telemetry-lab-fixture");
println!("CASE_OK rpm_database_write");
}
