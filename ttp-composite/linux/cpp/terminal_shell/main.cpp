/*
 * TTP composite: terminal_shell
 *
 * Rule under test
 *   Name:     Terminal shell in container
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A shell process with an attached terminal (tty != 0) is the
 *             entrypoint of a container (its parent is a container runtime or
 *             does not exist).
 *
 * Behavior
 *   1. Open a pseudo-terminal master (/dev/ptmx) and create a new session.
 *   2. Open the pseudo-terminal slave (/dev/pts/N), set it as the controlling
 *      terminal, and duplicate it onto stdin.
 *   3. Replace the process image with /bin/sh running printf of the success
 *      marker.
 */

#include <sys/ioctl.h>
#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"terminal_shell")) return 0;
    /* Acquire a pseudo-terminal as the session's controlling terminal, then become an
       interactive shell in place, as `docker exec -it CONTAINER sh` does. */
    int master = posix_openpt(O_RDWR | O_NOCTTY); CHECK(master >= 0);
    CHECK(grantpt(master) == 0); CHECK(unlockpt(master) == 0);
    const char *name = ptsname(master); CHECK(name != nullptr);
    if (getsid(0) != getpid()) CHECK(setsid() >= 0);
    int tty = open(name, O_RDWR); CHECK(tty >= 0);
    CHECK(ioctl(tty, TIOCSCTTY, 0) == 0);
    CHECK(dup2(tty, STDIN_FILENO) >= 0); CHECK(close(tty) == 0);
    /* The master stays open across exec: closing it would hang up the shell's terminal. */
    execl("/bin/sh", "sh", "-c", "printf '%s\\n' \"$1\"", "sh", "CASE_OK terminal_shell", static_cast<char *>(nullptr));
    CHECK(0);
}
