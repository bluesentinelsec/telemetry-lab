// Target rule: Polkit Local Privilege Escalation Vulnerability (CVE-2021-4034)
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"pkexec_empty_argv")) return 0;
    /* As an unprivileged account, execute pkexec with an empty argument vector (the
       CVE-2021-4034 shape). The installed polkit is patched and exits. */
    const char *args[] = {nullptr};
    std::string out;
    int status = spawn_program("/usr/bin/pkexec", args, 2000, out, 255);
    CHECK(status != 0);
    std::cout << "CASE_OK pkexec_empty_argv\n";
    return 0;
}
