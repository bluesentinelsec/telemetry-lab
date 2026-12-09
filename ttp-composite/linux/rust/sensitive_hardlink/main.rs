//! TTP composite: sensitive_hardlink
//!
//! Rule under test
//!   Name:     Create Hardlink Over Sensitive Files
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A hard link is created whose target is one of a curated set of
//!             sensitive files (such as /etc/shadow).
//!
//! Behavior
//!   1. Create a hard link at /tmp/lab/hard pointing to /etc/shadow.
//!   2. Verify the link and target share the same device and inode, then remove
//!      the link.
//!
//! Remarks
//!   /etc/shadow is a harness-prepared fixture; link and target are on the same
//!   filesystem (both under the container root).

fn main() {
    if !coverage_suite::begin("sensitive_hardlink") {
        return;
    }
    use std::os::unix::fs::MetadataExt;
    std::fs::hard_link("/etc/shadow", "/tmp/lab/hard").unwrap();
    let a = std::fs::metadata("/etc/shadow").unwrap();
    let b = std::fs::metadata("/tmp/lab/hard").unwrap();
    assert_eq!((a.dev(), a.ino()), (b.dev(), b.ino()));
    std::fs::remove_file("/tmp/lab/hard").unwrap();
    println!("CASE_OK sensitive_hardlink");
}
