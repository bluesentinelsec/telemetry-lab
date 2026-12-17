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
 *   binary built without cgo through Go's own resolver. Calls
 *   getaddrinfo("localhost", "80") with AF_UNSPEC and SOCK_STREAM hints; on
 *   Linux the resolver is in libc, on Windows it is in Winsock (ws2_32,
 *   between WSAStartup and WSACleanup).
 */

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <string.h>

int resolve_host(const char *host) {
    WSADATA wsa;
    if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) {
        return 1;
    }
    struct addrinfo hints;
    struct addrinfo *res = 0;
    memset(&hints, 0, sizeof hints);
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;
    if (getaddrinfo(host, "80", &hints, &res) != 0 || res == 0) {
        WSACleanup();
        return 1;
    }
    freeaddrinfo(res);
    WSACleanup();
    return 0;
}
#else
#include <netdb.h>
#include <string.h>

int resolve_host(const char *host) {
    struct addrinfo hints;
    struct addrinfo *res = 0;
    memset(&hints, 0, sizeof hints);
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;
    if (getaddrinfo(host, "80", &hints, &res) != 0 || res == 0) {
        return 1;
    }
    freeaddrinfo(res);
    return 0;
}
#endif

#ifndef PRIMITIVE_UNIT_TEST
int main(void) {
    return resolve_host("localhost");
}
#endif
