/*
 * TTP primitive: process_exec
 *
 *   Replace the current process image with a no-op program, exercising the
 *   execve telemetry path without process creation.
 *
 * Behavior
 *   1. Locate the program true through the PATH environment variable.
 *   2. Replace the current process image with it by execve, passing the single
 *      argument "true"; no new process is created.
 *   3. Exit with the status of true (0), or exit 1 if the exec fails.
 *
 * Remarks
 *   Linux only: Windows has no operation that replaces a process image in
 *   place, so the primitive is not built there. Uses execlp, as the C
 *   implementation does. The code calls only raw platform APIs and uses no C++
 *   standard-library type, so a namespace-scope std::string (stdlib_anchor)
 *   forces libstdc++ or libc++ to be linked; cpp/empty/main.cpp gives the full
 *   rationale. The anchor's destructor never runs because exec replaces the
 *   image, but the library is still linked and loaded.
 */

#include <string>
#include <unistd.h>

// Substrate anchor: forces the C++ standard library to be linked. See
// empty/main.cpp for the full rationale.
std::string stdlib_anchor;

int main() {
    execlp("true", "true", static_cast<char*>(nullptr));
    return 1;  // only reached if exec failed
}
