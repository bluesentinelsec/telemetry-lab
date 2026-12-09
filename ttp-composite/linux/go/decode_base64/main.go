// TTP composite: decode_base64
//
// Rule under test
//   Name:     Decoding Payload in Container
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A process spawned inside a container whose command line runs
//             base64 with a decode flag (--decode or -d).
//
// Behavior
//   1. Execute /usr/bin/base64 --decode against /tmp/lab/encoded and read the
//      decoded output.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("decode_base64") {
		return
	}
	cmd := exec.Command("/usr/bin/base64", "--decode", "/tmp/lab/encoded")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "telemetry-lab-fixture\n", "utility output")
	fmt.Printf("CASE_OK decode_base64\n")
}
