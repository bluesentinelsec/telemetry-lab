//! TTP composite: proc_self_fd_write
//!
//! Rule under test
//!   Name:     Modify Container Entrypoint
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: Opening /proc/self/exe or a /proc/self/fd/ path for writing by a
//!             process inside a container.
//!
//! Behavior
//!   1. Create /tmp/lab/entrypoint-fixture.
//!   2. Reopen it for writing through /proc/self/fd/<n> and write the fixture
//!      payload.
//!
//! Remarks
//!   Only a fixture file is modified, not a real container entrypoint.

use std::fs::OpenOptions;
use std::io::{Read, Seek, SeekFrom, Write};
use std::os::fd::AsRawFd;
fn main() {
    if !coverage_suite::begin("proc_self_fd_write") {
        return;
    }
    // Reopen an open file for writing through /proc/self/fd, the path family used to
    // overwrite a container entrypoint (CVE-2019-5736). Only a fixture file is written.
    let mut file = OpenOptions::new()
        .read(true)
        .write(true)
        .create(true)
        .truncate(true)
        .open("/tmp/lab/entrypoint-fixture")
        .unwrap();
    let path = format!("/proc/self/fd/{}", file.as_raw_fd());
    let mut alias = OpenOptions::new().read(true).write(true).open(path).unwrap();
    alias.write_all(coverage_suite::PAYLOAD).unwrap();
    drop(alias);
    let mut buf = vec![0; coverage_suite::PAYLOAD.len()];
    file.seek(SeekFrom::Start(0)).unwrap();
    file.read_exact(&mut buf).unwrap();
    drop(file);
    assert_eq!(buf, coverage_suite::PAYLOAD);
    println!("CASE_OK proc_self_fd_write");
}
