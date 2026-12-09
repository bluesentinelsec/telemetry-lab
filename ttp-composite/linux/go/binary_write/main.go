// TTP composite: binary_write
//
// Rule under test
//   Name:     Write below binary dir
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A file under a system binary directory such as /usr/bin opened
//             for writing, by a process that is not a package manager.
//
// Behavior
//   1. Create and write the fixture payload to /usr/bin/lab_fixture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("binary_write") {
		return
	}
	files.Write("/usr/bin/lab_fixture")
	fmt.Print("CASE_OK binary_write\n")
}
