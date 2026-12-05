// Target rule: Sudo Potential Privilege Escalation
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("sudoedit_escalation") {
        return;
    }
    // As an unprivileged account, start sudoedit in shell mode with an argument ending in
    // a backslash (the CVE-2021-3156 argument shape). The installed sudo is patched and,
    // without a terminal for a password, refuses.
    let (code, _) = coverage_suite::spawn_program(
        "/usr/bin/sudoedit",
        &["sudoedit", "-s", "telemetry-lab\\"],
        Some(2000),
    );
    assert_ne!(code, 0);
    println!("CASE_OK sudoedit_escalation");
}
