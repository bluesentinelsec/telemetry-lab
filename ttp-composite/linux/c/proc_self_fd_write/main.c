// Target rule: Modify Container Entrypoint
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/common.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"proc_self_fd_write")) return 0;
    /* Reopen an open file for writing through /proc/self/fd, the path family used to
       overwrite a container entrypoint (CVE-2019-5736). Only a fixture file is written. */
    FILE *file = fopen("/tmp/lab/entrypoint-fixture", "w+"); CHECK(file != NULL);
    char path[64]; CHECK(snprintf(path, sizeof path, "/proc/self/fd/%d", fileno(file)) > 0);
    FILE *alias = fopen(path, "r+"); CHECK(alias != NULL);
    CHECK(fputs(fixture_payload, alias) >= 0); CHECK(fclose(alias) == 0);
    char buf[sizeof fixture_payload] = {0};
    CHECK(fseek(file, 0, SEEK_SET) == 0);
    CHECK(fread(buf, 1, sizeof buf - 1, file) == sizeof buf - 1); CHECK(fclose(file) == 0);
    CHECK(strcmp(buf, fixture_payload) == 0);
    printf("CASE_OK proc_self_fd_write\n");
    return 0;
}
