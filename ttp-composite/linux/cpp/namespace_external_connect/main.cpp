/*
 * TTP composite: namespace_external_connect
 *
 * Rule under test
 *   Name:     Network Connection outside Local Subnet
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A network connection by a container whose pod namespace is
 *             listed as restricted to the local subnet, to a peer outside that
 *             subnet.
 *
 * Behavior
 *   1. Connect to 198.18.0.1:4445 and read the fixture payload.
 *
 * Remarks
 *   Depends on the harness: the container must be labelled with the
 *   telemetry-lab pod namespace (restricted to the local subnet by lab
 *   configuration) and a fixture peer must serve the payload at
 *   198.18.0.1:4445.
 */

#include "../internal/network.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"namespace_external_connect")) return 0;
    /* From a pod in a namespace restricted to the local subnet, connect to an address
       outside RFC 1918 space (an isolated fixture peer) and receive the payload. */
    int fd = socket(AF_INET, SOCK_STREAM, 0); CHECK(fd >= 0);
    struct sockaddr_in a = address("198.18.0.1", 4445);
    CHECK(connect(fd, (struct sockaddr *)&a, sizeof a) == 0);
    char buf[sizeof fixture_payload - 1];
    CHECK(recv(fd, buf, sizeof buf, MSG_WAITALL) == (ssize_t)sizeof buf); CHECK(close(fd) == 0);
    CHECK(memcmp(buf, fixture_payload, sizeof buf) == 0);
    std::cout << "CASE_OK namespace_external_connect\n";
    return 0;
}
