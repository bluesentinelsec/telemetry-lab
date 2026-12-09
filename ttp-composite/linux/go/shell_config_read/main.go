// TTP composite: shell_config_read
//
// Rule under test
//   Name:     Read Shell Configuration File
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A non-shell program opens a shell configuration file (such as
//             /root/.bashrc) for reading.
//
// Behavior
//   1. Open /root/.bashrc for reading and verify its contents.
//
// Remarks
//   /root/.bashrc is a harness-prepared fixture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("shell_config_read") {
		return
	}
	b, e := os.ReadFile("/root/.bashrc")
	fixture.Must(e)
	fixture.Check(string(b) == fixture.Payload, "bytes")
	fmt.Print("CASE_OK shell_config_read\n")
}
