// TTP composite: executable_chmod
//
// Rule under test
//   Name:     Container Drift Detected (chmod)
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A chmod inside a container that adds an execute bit (owner,
//             group, or other) to a file and succeeds.
//
// Behavior
//   1. Change the mode of /tmp/lab/executable-mode to 0700, adding the
//      owner-execute bit.
//
// Remarks
//   Relies on the fixture file prepared by the harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("executable_chmod") {
		return
	}
	fixture.Must(os.Chmod("/tmp/lab/executable-mode", 0700))
	st, e := os.Stat("/tmp/lab/executable-mode")
	fixture.Must(e)
	fixture.Check(st.Mode().Perm() == 0700, "mode")
	fmt.Print("CASE_OK executable_chmod\n")
}
