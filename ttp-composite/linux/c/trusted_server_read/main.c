// Target rule: Read sensitive file trusted after startup
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/common.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"trusted_server_read")) return 0;
    /* Runs as a web server (a runtime-staged copy named nginx). After more than five
       seconds of uptime, read the sensitive shadow fixture. */
    CHECK(sleep(6) == 0);
    FILE *file = fopen("/etc/shadow", "r"); CHECK(file != NULL);
    char buf[64] = {0}; CHECK(fgets(buf, sizeof buf, file) != NULL); CHECK(fclose(file) == 0);
    CHECK(strcmp(buf, fixture_payload) == 0);
    printf("CASE_OK trusted_server_read\n");
    return 0;
}
