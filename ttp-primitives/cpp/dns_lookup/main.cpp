/*
 * TTP primitive: dns_lookup
 *
 *   Resolve a hostname to addresses, exercising the name-resolution telemetry
 *   path.
 *
 * Behavior
 *   1. Resolve the hostname localhost to a list of addresses.
 *   2. Exit 0 if at least one address is returned, nonzero otherwise.
 *
 * Remarks
 *   The name localhost is resolved on the host itself, so the primitive needs
 *   no network access. The resolver is where the runtimes differ most: glibc
 *   resolves through NSS modules, musl through its built-in resolver, and a Go
 *   binary built without cgo through Go's own resolver. Makes the same
 *   getaddrinfo call as the C implementation. The code calls only raw platform
 *   APIs and uses no C++ standard-library type, so a namespace-scope
 *   std::string (stdlib_anchor) forces libstdc++ or libc++ to be linked;
 *   cpp/empty/main.cpp gives the full rationale.
 */

#include <cstring>
#include <string>
#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#else
#include <netdb.h>
#endif

// Substrate anchor: forces the C++ standard library to be linked. See
// empty/main.cpp for the full rationale.
static std::string stdlib_anchor;

int resolve_host(const char *host) {
#ifdef _WIN32
    WSADATA wsa;
    if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) {
        return 1;
    }
#endif
    struct addrinfo hints;
    struct addrinfo* res = nullptr;
    std::memset(&hints, 0, sizeof hints);
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;
    int rc = getaddrinfo(host, "80", &hints, &res);
    const bool found = rc == 0 && res != nullptr;
    if (found) {
        freeaddrinfo(res);
    }
#ifdef _WIN32
    WSACleanup();
#endif
    return found ? 0 : 1;
}

#ifndef PRIMITIVE_UNIT_TEST
int main() {
    return resolve_host("localhost");
}
#endif
