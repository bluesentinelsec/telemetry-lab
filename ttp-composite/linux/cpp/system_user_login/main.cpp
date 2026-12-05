// Target rule: System user interactive
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
