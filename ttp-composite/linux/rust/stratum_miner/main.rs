// Target rule: Detect crypto miners using the Stratum protocol
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("stratum_miner") {
        return;
    }
    // Start the fixed benign helper with a miner's Stratum pool arguments.
    coverage_suite::run_helper(
        "/opt/coverage/helper",
        &[
            "helper",
            "--url",
            "stratum+tcp://pool.telemetry-lab.invalid:3333",
            "--user",
            "telemetry-lab",
        ],
    );
    println!("CASE_OK stratum_miner");
}
