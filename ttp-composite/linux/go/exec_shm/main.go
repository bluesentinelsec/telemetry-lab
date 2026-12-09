// TTP composite: exec_shm
//
// Rule under test
//   Name:     Execution from /dev/shm
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A process spawned whose executable path (or working directory
//             with a relative executable) is under /dev/shm, when the
//             container image is not trusted.
//
// Behavior
//   1. Copy /opt/coverage/helper to /dev/shm/lab-helper with mode 0700.
//   2. Execute /dev/shm/lab-helper and read its output.
//   3. Remove /dev/shm/lab-helper.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("exec_shm") {
		return
	}
	process.ExecuteHelper("/dev/shm/lab-helper", false)
	fmt.Print("CASE_OK exec_shm\n")
}
