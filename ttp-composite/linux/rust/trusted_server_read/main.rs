// Target rule: Read sensitive file trusted after startup
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("trusted_server_read") {
        return;
    }
    // Runs as a web server (a runtime-staged copy named nginx). After more than five
    // seconds of uptime, read the sensitive shadow fixture.
    std::thread::sleep(std::time::Duration::from_secs(6));
    coverage_suite::read_file("/etc/shadow");
    println!("CASE_OK trusted_server_read");
}
