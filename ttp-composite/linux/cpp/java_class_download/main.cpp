// Target rule: Java Process Class File Download
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/network.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"java_class_download")) return 0;
    /* Runs as java (a runtime-staged copy) and receives a class file (0xCAFEBABE magic)
       from the fixture service with the sockets API. */
    int fd = socket(AF_INET, SOCK_STREAM, 0); CHECK(fd >= 0);
    struct sockaddr_in a = address("198.18.0.1", 4448);
    CHECK(connect(fd, (struct sockaddr *)&a, sizeof a) == 0);
    unsigned char buf[4 + sizeof fixture_payload - 1];
    CHECK(recv(fd, buf, sizeof buf, MSG_WAITALL) == (ssize_t)sizeof buf); CHECK(close(fd) == 0);
    CHECK(memcmp(buf, "\xca\xfe\xba\xbe", 4) == 0);
    CHECK(memcmp(buf + 4, fixture_payload, sizeof fixture_payload - 1) == 0);
    std::cout << "CASE_OK java_class_download\n";
    return 0;
}
