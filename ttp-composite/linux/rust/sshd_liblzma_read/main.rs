// Target rule: Backdoored library loaded into SSHD (CVE-2024-3094)
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("sshd_liblzma_read") {
        return;
    }
    // Runs as sshd (a runtime-staged copy) and reads a placeholder file carrying the
    // backdoored liblzma version in its name. The placeholder is not a library.
    coverage_suite::read_file("/tmp/lab/liblzma.so.5.6.1");
    println!("CASE_OK sshd_liblzma_read");
}
