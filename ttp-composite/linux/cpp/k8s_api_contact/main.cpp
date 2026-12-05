// Target rule: Contact K8S API Server From Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/network.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"k8s_api_contact")) return 0;
    /* Contact the API server the way in-cluster clients find it: the service address
       and port from the pod environment. The lab maps the API server's cluster name
       to an isolated fixture address that serves the payload. */
    const char *host = std::getenv("KUBERNETES_SERVICE_HOST"), *port = std::getenv("KUBERNETES_SERVICE_PORT");
    CHECK(host != NULL && port != NULL);
    int fd = socket(AF_INET, SOCK_STREAM, 0); CHECK(fd >= 0);
    struct sockaddr_in a = address(host, (unsigned short)atoi(port));
    CHECK(connect(fd, (struct sockaddr *)&a, sizeof a) == 0);
    char buf[sizeof fixture_payload - 1];
    CHECK(recv(fd, buf, sizeof buf, MSG_WAITALL) == (ssize_t)sizeof buf); CHECK(close(fd) == 0);
    CHECK(memcmp(buf, fixture_payload, sizeof buf) == 0);
    std::cout << "CASE_OK k8s_api_contact\n";
    return 0;
}
