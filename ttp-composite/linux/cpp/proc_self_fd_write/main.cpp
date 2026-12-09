/*
 * TTP composite: proc_self_fd_write
 *
 * Rule under test
 *   Name:     Modify Container Entrypoint
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: Opening /proc/self/exe or a /proc/self/fd/ path for writing by a
 *             process inside a container.
 *
 * Behavior
 *   1. Create /tmp/lab/entrypoint-fixture.
 *   2. Reopen it for writing through /proc/self/fd/<n> and write the fixture
 *      payload.
 *
 * Remarks
 *   Only a fixture file is modified, not a real container entrypoint.
 */

#include <cstdio>
#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"proc_self_fd_write")) return 0;
    /* Reopen an open file for writing through /proc/self/fd, the path family used to
       overwrite a container entrypoint (CVE-2019-5736). Only a fixture file is written.
       iostreams do not expose a descriptor, so the open file is a <cstdio> stream. */
    std::FILE *file = std::fopen("/tmp/lab/entrypoint-fixture", "w+"); CHECK(file != nullptr);
    const std::string path = "/proc/self/fd/" + std::to_string(fileno(file));
    std::fstream alias(path, std::ios::in | std::ios::out | std::ios::binary); CHECK(alias.is_open());
    alias.write(fixture_payload, sizeof(fixture_payload)-1);
    alias.close(); CHECK(!alias.fail());
    char buf[sizeof fixture_payload] = {0};
    CHECK(std::fseek(file, 0, SEEK_SET) == 0);
    CHECK(std::fread(buf, 1, sizeof buf - 1, file) == sizeof buf - 1); CHECK(std::fclose(file) == 0);
    CHECK(std::string(buf) == fixture_payload);
    std::cout << "CASE_OK proc_self_fd_write\n";
    return 0;
}
