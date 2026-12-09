// TTP composite: ssh_read
//
// Rule under test
//   Name:     Read ssh information
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A non-ssh program opens a file or directory under a user's .ssh
//             directory (including /root/.ssh) for reading.
//
// Behavior
//   1. Open /root/.ssh/lab_key for reading and read its contents.
//
// Remarks
//   /root/.ssh/lab_key is a harness-prepared fixture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("ssh_read") {
		return
	}
	files.Read("/root/.ssh/lab_key")
	fmt.Print("CASE_OK ssh_read\n")
}
