// Target rule: Read sensitive file trusted after startup
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include <chrono>
#include <thread>
#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"trusted_server_read")) return 0;
    /* Runs as a web server (a runtime-staged copy named nginx). After more than five
       seconds of uptime, read the sensitive shadow fixture. */
    std::this_thread::sleep_for(std::chrono::seconds(6));
    file_read("/etc/shadow");
    std::cout << "CASE_OK trusted_server_read\n";
    return 0;
}
