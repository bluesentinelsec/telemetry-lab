/*
 * TTP primitive: pipe_ipc
 *
 *   Pass a message through an anonymous pipe, exercising the pipe, read, and
 *   write telemetry family.
 *
 * Behavior
 *   1. Create an anonymous pipe.
 *   2. Write the 14 bytes "telemetry-lab\n" to the write end.
 *   3. Read 14 bytes back from the read end in the same process.
 *   4. Exit 0 if the bytes read equal the bytes written, nonzero otherwise.
 *
 * Remarks
 *   Both ends of the pipe stay in the one process; no child process and no
 *   thread is created. Uses the same platform calls as the C implementation.
 *   The code calls only raw platform APIs and uses no C++ standard-library
 *   type, so a namespace-scope std::string (stdlib_anchor) forces libstdc++ or
 *   libc++ to be linked; cpp/empty/main.cpp gives the full rationale.
 */

#include <cstring>
#include <string>
#ifdef _WIN32
#include <windows.h>
#else
#include <unistd.h>
#endif

// Substrate anchor: forces the C++ standard library to be linked. See
// empty/main.cpp for the full rationale.
std::string stdlib_anchor;

#ifdef _WIN32
int main() {
    HANDLE rd, wr;
    if (!CreatePipe(&rd, &wr, nullptr, 0)) {
        return 1;
    }
    const char msg[] = "telemetry-lab\n";
    const DWORD n = static_cast<DWORD>(sizeof(msg) - 1);
    DWORD done = 0;
    if (!WriteFile(wr, msg, n, &done, nullptr) || done != n) {
        CloseHandle(rd);
        CloseHandle(wr);
        return 1;
    }
    char buf[sizeof(msg)];
    DWORD got = 0;
    if (!ReadFile(rd, buf, n, &got, nullptr) || got != n) {
        CloseHandle(rd);
        CloseHandle(wr);
        return 1;
    }
    CloseHandle(rd);
    CloseHandle(wr);
    return std::memcmp(buf, msg, n) == 0 ? 0 : 1;
}
#else
int main() {
    int fds[2];
    if (pipe(fds) != 0) {
        return 1;
    }
    const char msg[] = "telemetry-lab\n";
    const std::size_t n = sizeof(msg) - 1;
    if (write(fds[1], msg, n) != static_cast<ssize_t>(n)) {
        return 1;
    }
    char buf[sizeof(msg)];
    if (read(fds[0], buf, n) != static_cast<ssize_t>(n)) {
        return 1;
    }
    close(fds[0]);
    close(fds[1]);
    return std::memcmp(buf, msg, n) == 0 ? 0 : 1;
}
#endif
