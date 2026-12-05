// Target rule: Polkit Local Privilege Escalation Vulnerability (CVE-2021-4034)
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
