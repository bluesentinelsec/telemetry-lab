/*
 * TTP composite: search_aws_credentials
 *
 * Rule under test
 *   Name:     Find AWS Credentials
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A grep process is launched with an argument containing an AWS
 *             credential token such as aws_access_key_id.
 *
 * Behavior
 *   1. Execute /usr/bin/grep with arguments aws_access_key_id and
 *      /tmp/lab/aws-search.
 *
 * Remarks
 *   /tmp/lab/aws-search is a synthetic credential fixture staged by the
 *   harness.
 */

#include "../internal/common.hpp"
#include "../internal/launch_fixture.h"

int main(int argc,char **argv) {
    if (!fixture_begin(argc,argv,"search_aws_credentials")) return 0;
    const char *args[] = {"/usr/bin/grep", "aws_access_key_id", "/tmp/lab/aws-search", NULL};
    launch_checked(args, "aws_access_key_id=telemetry-lab\n", NULL, NULL);
    std::cout << "CASE_OK search_aws_credentials\n";
    return 0;
}
