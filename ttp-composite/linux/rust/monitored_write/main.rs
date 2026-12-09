//! TTP composite: monitored_write
//!
//! Rule under test
//!   Name:     Write below monitored dir
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: Opening a file for writing below a monitored system directory
//!             such as /boot, /lib, /usr/lib, /usr/local/bin or /root/.ssh.
//!
//! Behavior
//!   1. Open /boot/lab_fixture with O_WRONLY, O_CREAT and O_TRUNC and write the
//!      fixture payload.

fn main() {
    if !coverage_suite::begin("monitored_write") {
        return;
    }
    coverage_suite::write_file("/boot/lab_fixture");
    println!("CASE_OK monitored_write");
}
