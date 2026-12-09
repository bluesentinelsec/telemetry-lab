/*
 * TTP composite: stratum_miner
 *
 * Rule under test
 *   Name:     Detect crypto miners using the Stratum protocol
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A process is launched whose command line contains a Stratum
 *             mining-pool URL (stratum+tcp, stratum2+tcp, stratum+ssl or
 *             stratum2+ssl).
 *
 * Behavior
 *   1. Execute /opt/coverage/helper with arguments --url
 *      stratum+tcp://pool.telemetry-lab.invalid:3333 --user telemetry-lab.
 *
 * Remarks
 *   /opt/coverage/helper is the fixed benign lab helper; only its command-line
 *   arguments carry the Stratum URL.
 */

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
