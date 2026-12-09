// TTP composite: binary_rename
//
// Rule under test
//   Name:     Modify binary dirs
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A rename or removal of a file under a system binary directory
//             such as /usr/bin, by a process that is not a package manager.
//
// Behavior
//   1. Rename /usr/bin/lab_old to /usr/bin/lab_new.
//   2. Read back /usr/bin/lab_new.
//
// Remarks
//   Relies on the fixture file /usr/bin/lab_old prepared by the harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("binary_rename") {
		return
	}
	fixture.Must(os.Rename("/usr/bin/lab_old", "/usr/bin/lab_new"))
	_, err := os.Stat("/usr/bin/lab_old")
	fixture.Check(os.IsNotExist(err), "old path removed")
	files.Read("/usr/bin/lab_new")
	fmt.Print("CASE_OK binary_rename\n")
}
