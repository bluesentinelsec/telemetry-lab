/*
 * TTP composite: metadata_cloud
 *
 * Rule under test
 *   Name:     Contact cloud metadata service from container
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: An outbound connection from a process inside a container to the
 *             cloud instance metadata address 169.254.169.254.
 *
 * Behavior
 *   1. Bind a TCP listener on 169.254.169.254:80 and connect to it, exchanging
 *      the fixture payload in both directions.
 *
 * Remarks
 *   The 169.254.169.254 endpoint is the program's own in-container listener;
 *   no real cloud metadata service is contacted.
 */

#include "../internal/network.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"metadata_cloud")) return 0;
    tcp_exchange("169.254.169.254",0);
    std::cout << "CASE_OK metadata_cloud\n";
    return 0;
}
