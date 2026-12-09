// TTP composite: dev_file
//
// Rule under test
//   Name:     Create files below dev
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A regular file created directly under /dev (creat, or open with
//             O_CREAT) by a process that is not a known device-management
//             binary.
//
// Behavior
//   1. Create and write the fixture payload to /dev/lab_fixture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("dev_file") {
		return
	}
	files.Write("/dev/lab_fixture")
	fmt.Print("CASE_OK dev_file\n")
}
