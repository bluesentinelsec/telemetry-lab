/*
 * TTP composite: cron_write
 *
 * Rule under test
 *   Name:     Schedule Cron Jobs
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A file whose path starts with /etc/cron opened for writing, or a
 *             process named crontab being spawned.
 *
 * Behavior
 *   1. Create and write the fixture payload to /etc/cron.d/lab_fixture.
 */

#include "../internal/file_io.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"cron_write")) return 0;
    file_write("/etc/cron.d/lab_fixture");
    std::cout << "CASE_OK cron_write\n";
    return 0;
}
