// TTP composite: binary_mkdir
//
// Rule under test
//   Name:     Mkdir binary dirs
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A mkdir creating a directory under a system binary directory
//             such as /usr/bin, by a process that is not a package manager.
//
// Behavior
//   1. Create the directory /usr/bin/lab_directory.
//   2. Remove the directory /usr/bin/lab_directory.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("binary_mkdir") {
		return
	}
	fixture.Must(os.Mkdir("/usr/bin/lab_directory", 0700))
	st, err := os.Stat("/usr/bin/lab_directory")
	fixture.Must(err)
	fixture.Check(st.IsDir(), "directory created")
	fixture.Must(os.Remove("/usr/bin/lab_directory"))
	fmt.Print("CASE_OK binary_mkdir\n")
}
