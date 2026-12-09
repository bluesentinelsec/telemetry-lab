// TTP composite: proxy_environment
//
// Rule under test
//   Name:     Program run with disallowed http proxy env
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: Execution of curl or wget with an HTTP_PROXY environment
//             variable set.
//
// Behavior
//   1. Execute /usr/bin/curl -fsS --noproxy "*"
//      http://198.18.0.1:18080/fixture with the HTTP_PROXY environment
//      variable set to http://198.18.0.1:18081.
//
// Remarks
//   HTTP_PROXY is set only to satisfy the rule; curl is passed --noproxy "*",
//   so the actual request goes directly to the fixture at 198.18.0.1:18080 and
//   the proxy is never used.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
	"os/exec"
)

func main() {
	if !fixture.Begin("proxy_environment") {
		return
	}
	cmd := exec.Command("/usr/bin/curl", "-fsS", "--noproxy", "*", "http://198.18.0.1:18080/fixture")
	cmd.Env = append(os.Environ(), "HTTP_PROXY=http://198.18.0.1:18081")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "telemetry-lab-fixture\n", "utility output")
	fmt.Print("CASE_OK proxy_environment\n")
}
