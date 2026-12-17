/*
 * TTP primitive: tcp_server
 *
 *   Accept a TCP connection, receive data, and reply, exercising the server
 *   side of the network-connection telemetry family.
 *
 * Behavior
 *   1. Bind a TCP listener to 127.0.0.1 on an ephemeral port (port 0).
 *   2. Connect a client socket to that port and accept the connection in the
 *      same process.
 *   3. Send the 14 bytes "telemetry-lab\n" from the client socket and receive
 *      them on the accepted socket.
 *   4. Send the same 14 bytes back from the accepted socket and receive them
 *      on the client socket.
 *   5. Exit 0 if both transfers complete, nonzero otherwise.
 *
 * Remarks
 *   The program plays both client and server on loopback and creates no thread
 *   of its own: the connect completes through the kernel listen backlog before
 *   accept is called. The client is scaffolding for the server path;
 *   tcp_client is the primitive that emphasizes the client path. The code
 *   calls only raw platform APIs and uses no C++ standard-library type, so a
 *   namespace-scope std::string (stdlib_anchor) forces libstdc++ or libc++ to
 *   be linked; cpp/empty/main.cpp gives the full rationale.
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
        listen(lst, 1) != 0) {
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

    SOCKET cli = socket(AF_INET, SOCK_STREAM, 0);
    if (cli == INVALID_SOCKET ||
        connect(cli, reinterpret_cast<struct sockaddr*>(&addr), sizeof addr) != 0) {
        closesocket(lst);
        WSACleanup();
        return 1;
    }
    SOCKET srv = accept(lst, nullptr, nullptr);
    if (srv == INVALID_SOCKET) {
        closesocket(cli);
        closesocket(lst);
        WSACleanup();
        return 1;
    }

    const char req[] = "telemetry-lab\n";
    const int n = static_cast<int>(sizeof(req) - 1);
    if (send(cli, req, n, 0) != n) {
        closesocket(srv);
        closesocket(cli);
        closesocket(lst);
        WSACleanup();
        return 1;
    }
    char buf[sizeof(req)];
    bool ok = recv(srv, buf, n, MSG_WAITALL) == n;
    ok = ok && send(srv, buf, n, 0) == n;  // echo reply
    char reply[sizeof(req)];
    ok = ok && recv(cli, reply, n, MSG_WAITALL) == n;  // the client reads the reply
    ok = ok && std::memcmp(reply, req, n) == 0;

    closesocket(cli);
    closesocket(srv);
    closesocket(lst);
    WSACleanup();
    return ok ? 0 : 1;
}
#else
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
        listen(lst, 1) != 0) {
        return 1;
    }
    socklen_t alen = sizeof addr;
    if (getsockname(lst, reinterpret_cast<struct sockaddr*>(&addr), &alen) != 0) {
        return 1;
    }

    int cli = socket(AF_INET, SOCK_STREAM, 0);
    if (cli < 0 ||
        connect(cli, reinterpret_cast<struct sockaddr*>(&addr), sizeof addr) != 0) {
        return 1;
    }
    int srv = accept(lst, nullptr, nullptr);
    if (srv < 0) {
        return 1;
    }

    const char req[] = "telemetry-lab\n";
    const std::size_t n = sizeof(req) - 1;
    if (send(cli, req, n, 0) != static_cast<ssize_t>(n)) {
        return 1;
    }
    char buf[sizeof(req)];
    bool ok = recv(srv, buf, n, MSG_WAITALL) == static_cast<ssize_t>(n);
    ok = ok && send(srv, buf, n, 0) == static_cast<ssize_t>(n);  // echo reply
    char reply[sizeof(req)];
    ok = ok && recv(cli, reply, n, MSG_WAITALL) == static_cast<ssize_t>(n);  // the client reads the reply
    ok = ok && std::memcmp(reply, req, n) == 0;

    close(cli);
    close(srv);
    close(lst);
    return ok ? 0 : 1;
}
#endif
