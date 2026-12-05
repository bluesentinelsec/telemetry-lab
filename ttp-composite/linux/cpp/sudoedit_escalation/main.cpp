// Target rule: Sudo Potential Privilege Escalation
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
