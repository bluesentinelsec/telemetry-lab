// TTP composite: setid_mode
//
// Rule under test
//   Name:     Set Setuid or Setgid bit
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A chmod sets the setuid or setgid bit on a file.
//
// Behavior
//   1. Open /tmp/lab/mode for writing and write the payload bytes.
//   2. Chmod /tmp/lab/mode to mode 0600 with the setuid bit set.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("setid_mode") {
		return
	}
	files.Write("/tmp/lab/mode")
	fixture.Must(os.Chmod("/tmp/lab/mode", 0600|os.ModeSetuid))
	st, err := os.Stat("/tmp/lab/mode")
	fixture.Must(err)
	fixture.Check(st.Mode()&os.ModeSetuid != 0, "setuid mode")
	fmt.Print("CASE_OK setid_mode\n")
}
