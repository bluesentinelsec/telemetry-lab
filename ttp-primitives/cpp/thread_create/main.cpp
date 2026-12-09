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
 *   Uses std::thread, a C++ standard-library facility, so libstdc++ or libc++
 *   is linked naturally and no explicit anchor is needed.
 */

#include <thread>

int main() {
    std::thread t([] {});
    t.join();
    return 0;
}
