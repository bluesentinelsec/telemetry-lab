/*
 * TTP composite: host_path_read
 *
 * Rule under test
 *   Name:     Container Access to Host Sensitive Paths
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A process inside a container opening a path under /host/,
 *             /rootfs/, or /hostfs/ for reading or writing.
 *
 * Behavior
 *   1. Open /host/telemetry-lab/fixture for reading and compare its bytes to
 *      the fixture payload.
 *
 * Remarks
 *   The path is a read-only bind mount of a host fixture provided by the
 *   harness.
 */

#include "../internal/file_io.hpp"

int main(int argc,char **argv) {
    if (!fixture_begin(argc,argv,"host_path_read")) return 0;
    file_read("/host/telemetry-lab/fixture");
    std::cout << "CASE_OK host_path_read\n";
    return 0;
}
