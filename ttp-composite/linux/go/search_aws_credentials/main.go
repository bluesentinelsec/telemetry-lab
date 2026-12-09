// TTP composite: search_aws_credentials
//
// Rule under test
//   Name:     Find AWS Credentials
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A grep process is launched with an argument containing an AWS
//             credential token such as aws_access_key_id.
//
// Behavior
//   1. Execute /usr/bin/grep with arguments aws_access_key_id and
//      /tmp/lab/aws-search.
//
// Remarks
//   /tmp/lab/aws-search is a synthetic credential fixture staged by the
//   harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("search_aws_credentials") {
		return
	}
	cmd := exec.Command("/usr/bin/grep", "aws_access_key_id", "/tmp/lab/aws-search")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "aws_access_key_id=telemetry-lab\n", "utility output")
	fmt.Printf("CASE_OK search_aws_credentials\n")
}
