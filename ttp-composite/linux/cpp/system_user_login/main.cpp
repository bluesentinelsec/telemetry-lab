/*
 * TTP composite: system_user_login
 *
 * Rule under test
 *   Name:     System user interactive
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A system (service) account such as daemon spawns an interactive
 *             process, where interactive means the login program or a
 *             descendant of an sshd session.
 *
 * Behavior
 *   1. As uid and gid 1 (daemon), execute /bin/login with stdin from
 *      /dev/null.
 *
 * Remarks
 *   Runs as the daemon system account, which is what satisfies the system-user
 *   condition; login requires root and a terminal and so exits without logging
 *   anyone in.
 */

#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"system_user_login")) return 0;
    /* As the daemon system account (uid/gid 1), start the login program. Without a
       terminal and root privileges login refuses; the measured behavior is its start. */
    const char *args[] = {"login", nullptr};
    std::string out;
    int status = spawn_program("/bin/login", args, 1, out, 255);
    CHECK(status != 0);
    std::cout << "CASE_OK system_user_login\n";
    return 0;
}
