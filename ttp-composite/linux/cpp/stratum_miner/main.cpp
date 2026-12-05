// Target rule: Detect crypto miners using the Stratum protocol
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"stratum_miner")) return 0;
    /* Start the fixed benign helper with a miner's Stratum pool arguments. */
    const char *args[] = {"helper", "--url", "stratum+tcp://pool.telemetry-lab.invalid:3333",
                          "--user", "telemetry-lab", nullptr};
    run_helper("/opt/coverage/helper", args);
    std::cout << "CASE_OK stratum_miner\n";
    return 0;
}
