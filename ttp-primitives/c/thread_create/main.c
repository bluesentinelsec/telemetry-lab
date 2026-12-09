/*
 * TTP primitive: thread_create
 *
 *   Create one worker and wait for it to finish, exercising the
 *   thread-lifecycle telemetry path.
 *
 * Behavior
 *   1. Start one worker that does nothing (an operating-system thread in C,
 *      C++ and Rust; a goroutine in Go).
 *   2. Wait for the worker to finish.
 *   3. Exit 0.
 *
 * Remarks
 *   Uses pthread_create and pthread_join on Linux, and CreateThread and
 *   WaitForSingleObject on Windows.
 */

#ifdef _WIN32
#include <windows.h>

static DWORD WINAPI worker(LPVOID arg) {
    (void)arg;
    return 0;
}

int main(void) {
    HANDLE t = CreateThread(NULL, 0, worker, NULL, 0, NULL);
    if (t == NULL) {
        return 1;
    }
    if (WaitForSingleObject(t, INFINITE) != WAIT_OBJECT_0) {
        CloseHandle(t);
        return 1;
    }
    CloseHandle(t);
    return 0;
}
#else
#include <pthread.h>

static void *worker(void *arg) {
    (void)arg;
    return 0;
}

int main(void) {
    pthread_t t;
    if (pthread_create(&t, 0, worker, 0) != 0) {
        return 1;
    }
    if (pthread_join(t, 0) != 0) {
        return 1;
    }
    return 0;
}
#endif
