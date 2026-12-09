// TTP composite: shell_config_write
//
// Rule under test
//   Name:     Modify Shell Configuration File
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A non-shell program opens a shell configuration file (such as
//             /root/.bashrc) for writing.
//
// Behavior
//   1. Open /root/.bashrc for writing and write the payload bytes.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("shell_config_write") {
		return
	}
	files.Write("/root/.bashrc")
	fmt.Print("CASE_OK shell_config_write\n")
}
