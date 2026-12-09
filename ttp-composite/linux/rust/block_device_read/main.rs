//! TTP composite: block_device_read
//!
//! Rule under test
//!   Name:     Privileged Container Device Access
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A process inside a container opening a raw block device for
//!             reading or writing (a path starting with /dev/sd, /dev/nvme,
//!             /dev/vd, or /dev/xvd, or /dev/mem or /dev/kmem).
//!
//! Behavior
//!   1. Open the block device /dev/vdb for reading.
//!   2. Read its first bytes and compare them to the fixture payload.
//!
//! Remarks
//!   The harness backs /dev/vdb with a read-only loop device over a fixture
//!   image, not a real disk.

use std::fs::File;
use std::io::Read;
fn main() {
    if !coverage_suite::begin("block_device_read") {
        return;
    }
    // Read the start of a block device passed into the container as /dev/vdb. The
    // harness backs it with a read-only loop device over a fixture image, never a
    // real disk.
    let mut f = File::open("/dev/vdb").unwrap();
    let mut buf = vec![0; coverage_suite::PAYLOAD.len()];
    f.read_exact(&mut buf).unwrap();
    drop(f);
    assert_eq!(buf, coverage_suite::PAYLOAD);
    println!("CASE_OK block_device_read");
}
