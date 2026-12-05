// Target rule: Privileged Container Device Access
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/common.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"block_device_read")) return 0;
    /* Read the start of a block device passed into the container as /dev/vdb. The
       harness backs it with a read-only loop device over a fixture image, never a
       real disk. */
    FILE *f = fopen("/dev/vdb", "rb"); CHECK(f != NULL);
    char buf[sizeof fixture_payload - 1];
    CHECK(fread(buf, 1, sizeof buf, f) == sizeof buf); CHECK(fclose(f) == 0);
    CHECK(memcmp(buf, fixture_payload, sizeof buf) == 0);
    printf("CASE_OK block_device_read\n");
    return 0;
}
