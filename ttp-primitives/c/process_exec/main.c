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
 *   place, so the primitive is not built there. Uses execlp, so the C library
 *   performs the PATH search.
 */

#include <unistd.h>

int main(void) {
    execlp("true", "true", (char *)0);
    return 1; /* only reached if exec failed */
}
