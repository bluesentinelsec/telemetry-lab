/*
 * TTP composite: block_device_read
 *
 * Rule under test
 *   Name:     Privileged Container Device Access
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A process inside a container opening a raw block device for
 *             reading or writing (a path starting with /dev/sd, /dev/nvme,
 *             /dev/vd, or /dev/xvd, or /dev/mem or /dev/kmem).
 *
 * Behavior
 *   1. Open the block device /dev/vdb for reading.
 *   2. Read its first bytes and compare them to the fixture payload.
 *
 * Remarks
 *   The harness backs /dev/vdb with a read-only loop device over a fixture
 *   image, not a real disk.
 */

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
