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
 *   thread is created. Uses pipe, write and read on Linux, and CreatePipe,
 *   WriteFile and ReadFile on Windows.
 */

#ifdef _WIN32
#include <windows.h>
#include <string.h>

int main(void) {
    HANDLE rd, wr;
    if (!CreatePipe(&rd, &wr, NULL, 0)) {
        return 1;
    }
    const char msg[] = "telemetry-lab\n";
    const DWORD n = (DWORD)(sizeof(msg) - 1);
    DWORD done = 0;
    if (!WriteFile(wr, msg, n, &done, NULL) || done != n) {
        CloseHandle(rd);
        CloseHandle(wr);
        return 1;
    }
    char buf[sizeof(msg)];
    DWORD got = 0;
    if (!ReadFile(rd, buf, n, &got, NULL) || got != n) {
        CloseHandle(rd);
        CloseHandle(wr);
        return 1;
    }
    CloseHandle(rd);
    CloseHandle(wr);
    return memcmp(buf, msg, n) == 0 ? 0 : 1;
}
#else
#include <string.h>
#include <unistd.h>

int main(void) {
    int fds[2];
    if (pipe(fds) != 0) {
        return 1;
    }
    const char msg[] = "telemetry-lab\n";
    const size_t n = sizeof(msg) - 1;
    if (write(fds[1], msg, n) != (ssize_t)n) {
        return 1;
    }
    char buf[sizeof(msg)];
    if (read(fds[0], buf, n) != (ssize_t)n) {
        return 1;
    }
    close(fds[0]);
    close(fds[1]);
    return memcmp(buf, msg, n) == 0 ? 0 : 1;
}
#endif
