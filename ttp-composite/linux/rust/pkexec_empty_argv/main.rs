//! TTP composite: pkexec_empty_argv
//!
//! Rule under test
//!   Name:     Polkit Local Privilege Escalation Vulnerability (CVE-2021-4034)
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: Execution of pkexec with an empty argument vector by a user
//!             whose login uid is not 0.
//!
//! Behavior
//!   1. Execute /usr/bin/pkexec with an empty argument vector (argc 0),
//!      dropping to uid and gid 2000.
//!
//! Remarks
//!   Runs as the unprivileged labfixture uid/gid 2000; the installed pkexec is
//!   patched against CVE-2021-4034 and exits nonzero.

fn main() {
    if !coverage_suite::begin("pkexec_empty_argv") {
        return;
    }
    // As an unprivileged account, execute pkexec with an empty argument vector (the
    // CVE-2021-4034 shape). The installed polkit is patched and exits. std always sets
    // argv[0], so the launch uses libc fork and execve.
    let code = coverage_suite::spawn_empty_argv(c"/usr/bin/pkexec", 2000);
    assert_ne!(code, 0);
    println!("CASE_OK pkexec_empty_argv");
}
