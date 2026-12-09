//! TTP composite: sensitive_symlink
//!
//! Rule under test
//!   Name:     Create Symlink Over Sensitive Files
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A symbolic link is created pointing at one of a curated set of
//!             sensitive files or directories (such as /etc/shadow).
//!
//! Behavior
//!   1. Create a symbolic link at /tmp/lab/link pointing to /etc/shadow, then
//!      remove it.

fn main() {
    if !coverage_suite::begin("sensitive_symlink") {
        return;
    }
    std::os::unix::fs::symlink("/etc/shadow", "/tmp/lab/link").unwrap();
    assert_eq!(
        std::fs::read_link("/tmp/lab/link").unwrap(),
        std::path::Path::new("/etc/shadow")
    );
    std::fs::remove_file("/tmp/lab/link").unwrap();
    println!("CASE_OK sensitive_symlink");
}
