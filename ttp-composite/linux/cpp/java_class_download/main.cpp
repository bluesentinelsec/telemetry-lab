/*
 * TTP composite: java_class_download
 *
 * Rule under test
 *   Name:     Java Process Class File Download
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A java process reading from a network socket (recvfrom) a buffer
 *             that contains the 0xCAFEBABE Java class-file magic.
 *
 * Behavior
 *   1. Open a TCP connection to 198.18.0.1:4448.
 *   2. Receive the four magic bytes 0xCAFEBABE followed by the fixture
 *      payload.
 *
 * Remarks
 *   The program runs as a copy named java staged by the harness so the process
 *   image name ends in 'java', which the rule requires; the fixture service
 *   supplies the class-file magic.
 */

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
