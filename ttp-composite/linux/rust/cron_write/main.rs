//! TTP composite: cron_write
//!
//! Rule under test
//!   Name:     Schedule Cron Jobs
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A file whose path starts with /etc/cron opened for writing, or a
//!             process named crontab being spawned.
//!
//! Behavior
//!   1. Create and write the fixture payload to /etc/cron.d/lab_fixture.

fn main() {
    if !coverage_suite::begin("cron_write") {
        return;
    }
    coverage_suite::write_file("/etc/cron.d/lab_fixture");
    println!("CASE_OK cron_write");
}
