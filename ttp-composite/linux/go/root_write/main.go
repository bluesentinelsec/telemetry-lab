// TTP composite: root_write
//
// Rule under test
//   Name:     Write below root
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A process opens a file directly under / or /root for writing,
//             outside a set of known-benign root paths.
//
// Behavior
//   1. Open /root/lab_fixture for writing and write the payload bytes.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("root_write") {
		return
	}
	files.Write("/root/lab_fixture")
	fmt.Print("CASE_OK root_write\n")
}
