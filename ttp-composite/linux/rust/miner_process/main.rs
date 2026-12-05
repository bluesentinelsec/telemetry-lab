// Target rule: Known Cryptominer Process Executed
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("miner_process") {
        return;
    }
    // Run the benign helper, staged before capture under a known miner's name.
    coverage_suite::run_helper("/opt/lab-victim/xmrig", &["xmrig"]);
    println!("CASE_OK miner_process");
}
