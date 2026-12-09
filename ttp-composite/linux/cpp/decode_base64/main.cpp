/*
 * TTP composite: decode_base64
 *
 * Rule under test
 *   Name:     Decoding Payload in Container
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A process spawned inside a container whose command line runs
 *             base64 with a decode flag (--decode or -d).
 *
 * Behavior
 *   1. Execute /usr/bin/base64 --decode against /tmp/lab/encoded and read the
 *      decoded output.
 */

#include "../internal/common.hpp"
#include "../internal/launch_fixture.h"

int main(int argc,char **argv) {
    if (!fixture_begin(argc,argv,"decode_base64")) return 0;
    const char *args[] = {"/usr/bin/base64", "--decode", "/tmp/lab/encoded", NULL};
    launch_checked(args, "telemetry-lab-fixture\n", NULL, NULL);
    std::cout << "CASE_OK decode_base64\n";
    return 0;
}
