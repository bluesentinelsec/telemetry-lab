// Target rule: Privileged Container Device Access
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
