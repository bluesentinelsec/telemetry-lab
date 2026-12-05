// Target rule: Network Connection outside Local Subnet
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
