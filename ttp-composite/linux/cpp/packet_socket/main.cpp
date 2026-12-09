/*
 * TTP composite: packet_socket
 *
 * Rule under test
 *   Name:     Packet socket created in container
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: Creation of an AF_PACKET socket by a process inside a container.
 *
 * Behavior
 *   1. Create an AF_PACKET SOCK_RAW socket with protocol ETH_P_ALL, then close
 *      it.
 *
 * Remarks
 *   Requires CAP_NET_RAW, granted by the harness; the socket is closed
 *   immediately and captures no traffic.
 */

#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"packet_socket")) return 0;
    /* Linux ETH_P_ALL; avoid importing glibc-specific kernel header paths. */
    int fd=socket(AF_PACKET,SOCK_RAW,htons(0x0003)); CHECK(fd >= 0); CHECK(close(fd) == 0);
    std::cout << "CASE_OK packet_socket\n";
    return 0;
}
