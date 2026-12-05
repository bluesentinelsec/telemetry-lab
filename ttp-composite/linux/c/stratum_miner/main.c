// Target rule: Detect crypto miners using the Stratum protocol
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/process.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"stratum_miner")) return 0;
    /* Start the fixed benign helper with a miner's Stratum pool arguments. */
    char *args[] = {"helper", "--url", "stratum+tcp://pool.telemetry-lab.invalid:3333",
                    "--user", "telemetry-lab", NULL};
    run_helper("/opt/coverage/helper", args);
    printf("CASE_OK stratum_miner\n");
    return 0;
}
