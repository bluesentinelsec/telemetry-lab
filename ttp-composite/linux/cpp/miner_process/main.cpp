/*
 * TTP composite: miner_process
 *
 * Rule under test
 *   Name:     Known Cryptominer Process Executed
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: Execution of a process whose name matches a known cryptominer
 *             binary (such as xmrig).
 *
 * Behavior
 *   1. Execute /opt/lab-victim/xmrig and require its HELPER_OK output.
 *
 * Remarks
 *   The xmrig binary is the benign lab helper staged at /opt/lab-victim/xmrig
 *   by the harness; it only prints HELPER_OK.
 */

#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"miner_process")) return 0;
    /* Run the benign helper, staged before capture under a known miner's name. */
    const char *args[] = {"xmrig", nullptr};
    run_helper("/opt/lab-victim/xmrig", args);
    std::cout << "CASE_OK miner_process\n";
    return 0;
}
