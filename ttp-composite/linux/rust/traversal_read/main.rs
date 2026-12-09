//! TTP composite: traversal_read
//!
//! Rule under test
//!   Name:     Directory traversal monitored file read
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A monitored file (such as one under /etc, a .ssh directory, or
//!             id_rsa) is opened for reading through a path containing at least
//!             two "../" traversal components, by a process whose parent is not
//!             a shell.
//!
//! Behavior
//!   1. Open /tmp/lab/../../etc/shadow for reading, preserving the traversal
//!      components in the path, and read its contents.
//!
//! Remarks
//!   The raw path keeps both "./" components so the rule's traversal predicate
//!   matches; /etc/shadow is a harness-prepared fixture.

fn main() {
    if !coverage_suite::begin("traversal_read") {
        return;
    }
    coverage_suite::read_file("/tmp/lab/../../etc/shadow");
    println!("CASE_OK traversal_read");
}
