// TTP composite: authorized_keys
//
// Rule under test
//   Name:     Adding ssh keys to authorized_keys
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A process writing to a file named authorized_keys under a user's
//             .ssh directory or under /root/.ssh, when the process is not a
//             known ssh binary.
//
// Behavior
//   1. Create and write the fixture payload to /root/.ssh/authorized_keys.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("authorized_keys") {
		return
	}
	files.Write("/root/.ssh/authorized_keys")
	fmt.Print("CASE_OK authorized_keys\n")
}
