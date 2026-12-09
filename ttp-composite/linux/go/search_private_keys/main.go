// TTP composite: search_private_keys
//
// Rule under test
//   Name:     Search Private Keys or Passwords
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A grep process is launched with an argument containing a
//             private-key or password marker such as BEGIN PRIVATE.
//
// Behavior
//   1. Execute /usr/bin/grep with arguments "BEGIN PRIVATE" and
//      /tmp/lab/key-search.
//
// Remarks
//   /tmp/lab/key-search is a synthetic text fixture staged by the harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("search_private_keys") {
		return
	}
	cmd := exec.Command("/usr/bin/grep", "BEGIN PRIVATE", "/tmp/lab/key-search")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "BEGIN PRIVATE KEY telemetry-lab\n", "utility output")
	fmt.Printf("CASE_OK search_private_keys\n")
}
