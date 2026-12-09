/*
 * TTP composite: proc_environ
 *
 * Rule under test
 *   Name:     Read environment variable from /proc files
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: Opening a /proc/<pid>/environ file for reading by a process
 *             inside a container.
 *
 * Behavior
 *   1. Open /proc/self/environ and read it, confirming it contains
 *      TELEMETRY_LAB_FIXTURE=1.
 */

#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"proc_environ")) return 0;
    std::ifstream in("/proc/self/environ", std::ios::binary); CHECK(in.is_open());
    std::string data((std::istreambuf_iterator<char>(in)), {});
    CHECK(!in.bad() && data.find("TELEMETRY_LAB_FIXTURE=1") != std::string::npos);
    in.close(); CHECK(!in.fail());
    std::cout << "CASE_OK proc_environ\n";
    return 0;
}
