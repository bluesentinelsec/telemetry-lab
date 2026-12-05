// Target rule: Privileged Container Device Access
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"block_device_read")) return 0;
    /* Read the start of a block device passed into the container as /dev/vdb. The
       harness backs it with a read-only loop device over a fixture image, never a
       real disk. */
    std::ifstream in("/dev/vdb", std::ios::binary); CHECK(in.is_open());
    char buf[sizeof fixture_payload - 1];
    CHECK(in.read(buf, sizeof buf) && in.gcount() == (std::streamsize)sizeof buf);
    in.close(); CHECK(!in.fail());
    CHECK(memcmp(buf, fixture_payload, sizeof buf) == 0);
    std::cout << "CASE_OK block_device_read\n";
    return 0;
}
