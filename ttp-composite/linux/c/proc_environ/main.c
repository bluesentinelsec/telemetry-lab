/*
 * TTP composite: proc_environ
 *
 * Rule under test
 *   Name:     Read environment variable from /proc files
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: Opening a /proc/<pid>/environ file for reading by a process
 *             inside a container.
 *
 * Behavior
 *   1. Open /proc/self/environ and read it, confirming it contains
 *      TELEMETRY_LAB_FIXTURE=1.
 */

#include "../internal/common.h"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"proc_environ")) return 0;
    int fd=open("/proc/self/environ",O_RDONLY); CHECK(fd >= 0);
    char buf[16384]; ssize_t n=read(fd,buf,sizeof(buf)); CHECK(n > 0);
    const char expected[]="TELEMETRY_LAB_FIXTURE=1";
    CHECK(memmem(buf,(size_t)n,expected,sizeof(expected)-1) != NULL); CHECK(close(fd) == 0);
    printf("CASE_OK proc_environ\n");
    return 0;
}
