/*
 * TTP composite: sudoedit_escalation
 *
 * Rule under test
 *   Name:     Sudo Potential Privilege Escalation
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A user whose login uid is not 0 runs sudo or sudoedit with -s,
 *             -i or --login and an argument that contains "\ " or ends with a
 *             backslash (the CVE-2021-3156 argument shape).
 *
 * Behavior
 *   1. As uid and gid 2000, execute /usr/bin/sudoedit with arguments -s and
 *      "telemetry-lab\".
 *
 * Remarks
 *   Runs as the unprivileged labfixture account (uid/gid 2000); the installed
 *   sudo is patched and, without a terminal, refuses.
 */

#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"sudoedit_escalation")) return 0;
    /* As an unprivileged account, start sudoedit in shell mode with an argument ending in
       a backslash (the CVE-2021-3156 argument shape). The installed sudo is patched and,
       without a terminal for a password, refuses. */
    const char *args[] = {"sudoedit", "-s", "telemetry-lab\\", nullptr};
    std::string out;
    int status = spawn_program("/usr/bin/sudoedit", args, 2000, out, 255);
    CHECK(status != 0);
    std::cout << "CASE_OK sudoedit_escalation\n";
    return 0;
}
