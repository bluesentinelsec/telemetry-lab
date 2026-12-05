// Target rule: Exfiltrating Artifacts via Kubernetes Control Plane
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"entrypoint_tar_read")) return 0;
    /* Become tar in place, as `kubectl cp` does through the container runtime, and archive
       the fixture directory. tar's exit status is this program's; zero proves every file
       was read. The marker precedes the exec because nothing runs after it. */
    std::cout << "CASE_OK entrypoint_tar_read\n" << std::flush; CHECK(std::cout.good());
    execl("/usr/bin/tar", "tar", "-cf", "/tmp/lab/exfil.tar", "-C", "/tmp/lab", "transfer", static_cast<char *>(nullptr));
    CHECK(0);
}
