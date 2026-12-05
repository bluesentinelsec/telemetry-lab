// Target rule: System user interactive
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
