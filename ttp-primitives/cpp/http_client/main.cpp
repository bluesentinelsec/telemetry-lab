/*
 * TTP primitive: http_client
 *
 *   Perform an HTTP GET and an HTTP POST request, exercising the network
 *   telemetry family with HTTP framing in the payload.
 *
 * Behavior
 *   1. Bind a TCP listener to 127.0.0.1 on an ephemeral port (port 0).
 *   2. Connect a client socket to the listener, accept the connection, and
 *      send "GET / HTTP/1.0" with the header "Host: localhost" from the
 *      client.
 *   3. Read the request on the accepted socket, reply "HTTP/1.0 200 OK" with
 *      the 2-byte body "ok", and read the reply on the client.
 *   4. Repeat the exchange on a new connection with "POST / HTTP/1.0" carrying
 *      the 14-byte body "telemetry-lab\n".
 *   5. Exit 0 if both exchanges complete, nonzero otherwise.
 *
 * Remarks
 *   The requests are built by hand over a plain TCP socket; no HTTP or TLS
 *   library is used. The program plays both client and server on loopback and
 *   creates no thread of its own: the connect completes through the kernel
 *   listen backlog before accept is called. The code calls only raw platform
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
#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>
#endif

// Substrate anchor: forces the C++ standard library to be linked. See
// empty/main.cpp for the full rationale.
std::string stdlib_anchor;

#ifdef _WIN32
// One full HTTP exchange over loopback: client sends `request`, server reads it
// and replies, client reads the reply. Both ends stay open throughout, so no
// send races a closed peer. Returns 0 on success.
static int exchange(SOCKET lst, const struct sockaddr_in* addr, const char* request) {
    SOCKET cli = socket(AF_INET, SOCK_STREAM, 0);
    if (cli == INVALID_SOCKET) {
        return 1;
    }
    if (connect(cli, reinterpret_cast<const struct sockaddr*>(addr), sizeof *addr) != 0) {
        closesocket(cli);
        return 1;
    }
    SOCKET srv = accept(lst, nullptr, nullptr);
    if (srv == INVALID_SOCKET) {
        closesocket(cli);
        return 1;
    }

    int rn = static_cast<int>(std::strlen(request));
    bool ok = send(cli, request, rn, 0) == rn;

    const char* resp = "HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\nok";
    int sn = static_cast<int>(std::strlen(resp));

    char buf[512];
    if (ok) {
        ok = recv(srv, buf, rn, MSG_WAITALL) == rn &&
             std::memcmp(buf, request, rn) == 0;
    }
    if (ok) {
        ok = send(srv, resp, sn, 0) == sn;
    }
    if (ok) {
        ok = recv(cli, buf, sn, MSG_WAITALL) == sn &&
             std::memcmp(buf, resp, sn) == 0;
    }

    closesocket(srv);
    closesocket(cli);
    return ok ? 0 : 1;
}

int main() {
    WSADATA wsa;
    if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) {
        return 1;
    }
    SOCKET lst = socket(AF_INET, SOCK_STREAM, 0);
    if (lst == INVALID_SOCKET) {
        WSACleanup();
        return 1;
    }
    struct sockaddr_in addr;
    std::memset(&addr, 0, sizeof addr);
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    addr.sin_port = 0;  // ephemeral
    if (bind(lst, reinterpret_cast<struct sockaddr*>(&addr), sizeof addr) != 0 ||
        listen(lst, 2) != 0) {
        closesocket(lst);
        WSACleanup();
        return 1;
    }
    int alen = sizeof addr;
    if (getsockname(lst, reinterpret_cast<struct sockaddr*>(&addr), &alen) != 0) {
        closesocket(lst);
        WSACleanup();
        return 1;
    }

    const char* get = "GET / HTTP/1.0\r\nHost: localhost\r\n\r\n";
    const char* post = "POST / HTTP/1.0\r\nHost: localhost\r\n"
                       "Content-Length: 14\r\n\r\ntelemetry-lab\n";

    int rc = exchange(lst, &addr, get);
    if (rc == 0) {
        rc = exchange(lst, &addr, post);
    }
    closesocket(lst);
    WSACleanup();
    return rc;
}
#else
// One full HTTP exchange over loopback: client sends `request`, server reads it
// and replies, client reads the reply. Both ends stay open throughout, so no
// send races a closed peer. Returns 0 on success.
static int exchange(int lst, const struct sockaddr_in* addr, const char* request) {
    int cli = socket(AF_INET, SOCK_STREAM, 0);
    if (cli < 0) {
        return 1;
    }
    if (connect(cli, reinterpret_cast<const struct sockaddr*>(addr), sizeof *addr) != 0) {
        close(cli);
        return 1;
    }
    int srv = accept(lst, nullptr, nullptr);
    if (srv < 0) {
        close(cli);
        return 1;
    }

    std::size_t rn = std::strlen(request);
    bool ok = send(cli, request, rn, 0) == static_cast<ssize_t>(rn);

    const char* resp = "HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\nok";
    std::size_t sn = std::strlen(resp);

    char buf[512];
    if (ok) {
        ok = recv(srv, buf, rn, MSG_WAITALL) == static_cast<ssize_t>(rn) &&
             std::memcmp(buf, request, rn) == 0;
    }
    if (ok) {
        ok = send(srv, resp, sn, 0) == static_cast<ssize_t>(sn);
    }
    if (ok) {
        ok = recv(cli, buf, sn, MSG_WAITALL) == static_cast<ssize_t>(sn) &&
             std::memcmp(buf, resp, sn) == 0;
    }

    close(srv);
    close(cli);
    return ok ? 0 : 1;
}

int main() {
    int lst = socket(AF_INET, SOCK_STREAM, 0);
    if (lst < 0) {
        return 1;
    }
    struct sockaddr_in addr;
    std::memset(&addr, 0, sizeof addr);
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    addr.sin_port = 0;  // ephemeral
    if (bind(lst, reinterpret_cast<struct sockaddr*>(&addr), sizeof addr) != 0 ||
        listen(lst, 2) != 0) {
        return 1;
    }
    socklen_t alen = sizeof addr;
    if (getsockname(lst, reinterpret_cast<struct sockaddr*>(&addr), &alen) != 0) {
        return 1;
    }

    const char* get = "GET / HTTP/1.0\r\nHost: localhost\r\n\r\n";
    const char* post = "POST / HTTP/1.0\r\nHost: localhost\r\n"
                       "Content-Length: 14\r\n\r\ntelemetry-lab\n";

    int rc = exchange(lst, &addr, get);
    if (rc == 0) {
        rc = exchange(lst, &addr, post);
    }
    close(lst);
    return rc;
}
#endif
