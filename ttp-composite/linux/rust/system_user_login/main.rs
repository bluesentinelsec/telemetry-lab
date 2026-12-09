//! TTP composite: system_user_login
//!
//! Rule under test
//!   Name:     System user interactive
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A system (service) account such as daemon spawns an interactive
//!             process, where interactive means the login program or a
//!             descendant of an sshd session.
//!
//! Behavior
//!   1. As uid and gid 1 (daemon), execute /bin/login with stdin from
//!      /dev/null.
//!
//! Remarks
//!   Runs as the daemon system account, which is what satisfies the system-user
//!   condition; login requires root and a terminal and so exits without logging
//!   anyone in.

fn main() {
    if !coverage_suite::begin("system_user_login") {
        return;
    }
    // As the daemon system account (uid/gid 1), start the login program. Without a
    // terminal and root privileges login refuses; the measured behavior is its start.
    let (code, _) = coverage_suite::spawn_program("/bin/login", &["login"], Some(1));
    assert_ne!(code, 0);
    println!("CASE_OK system_user_login");
}
