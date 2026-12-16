/*
 * TTP primitive: spawn
 *
 *   Create one child process and wait for it to exit, exercising the
 *   process-lifecycle telemetry family.
 *   On Windows the child runs a command interpreter. process_exec instead
 *   runs a fixed executable directly. On Linux spawn creates a child while
 *   process_exec replaces the current image and keeps its PID.
 *
 * Behavior
 *   1. Start a child process that runs a no-op command (true on Linux, cmd /c
 *      exit on Windows).
 *   2. Wait for the child to exit.
 *   3. Exit 0 if the child exits with status 0, nonzero otherwise.
 *
 * Remarks
 *   Uses std::system with the same command lines as the C implementation, so
 *   the direct child is the command interpreter. std::system is a C runtime
 *   call and does not pull in the C++ standard library, so a namespace-scope
 *   std::string (stdlib_anchor) forces libstdc++ or libc++ to be linked;
 *   cpp/empty/main.cpp gives the full rationale.
 */

#include <cstdlib>
#include <string>

// Substrate anchor: forces the C++ standard library to be linked. See
// empty/main.cpp for the full rationale.
std::string stdlib_anchor;

int main() {
#ifdef _WIN32
    return std::system("cmd /c exit 0") != 0;
#else
    return std::system("true") != 0;
#endif
}
