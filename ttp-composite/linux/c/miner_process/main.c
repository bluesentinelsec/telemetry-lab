// Target rule: Known Cryptominer Process Executed
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/process.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"miner_process")) return 0;
    /* Run the benign helper, staged before capture under a known miner's name. */
    char *args[] = {"xmrig", NULL};
    run_helper("/opt/lab-victim/xmrig", args);
    printf("CASE_OK miner_process\n");
    return 0;
}
