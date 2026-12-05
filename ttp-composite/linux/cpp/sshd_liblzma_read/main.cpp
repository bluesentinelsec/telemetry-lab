// Target rule: Backdoored library loaded into SSHD (CVE-2024-3094)
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"sshd_liblzma_read")) return 0;
    /* Runs as sshd (a runtime-staged copy) and reads a placeholder file carrying the
       backdoored liblzma version in its name. The placeholder is not a library. */
    file_read("/tmp/lab/liblzma.so.5.6.1");
    std::cout << "CASE_OK sshd_liblzma_read\n";
    return 0;
}
