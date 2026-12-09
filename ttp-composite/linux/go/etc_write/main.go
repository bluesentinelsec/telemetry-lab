// TTP composite: etc_write
//
// Rule under test
//   Name:     Write below etc
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A file directly below /etc opened for writing, outside the
//             stock-excluded paths.
//
// Behavior
//   1. Create and write the fixture payload to /etc/lab_fixture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("etc_write") {
		return
	}
	files.Write("/etc/lab_fixture")
	fmt.Print("CASE_OK etc_write\n")
}
