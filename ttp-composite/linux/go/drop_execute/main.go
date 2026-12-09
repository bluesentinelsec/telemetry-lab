// TTP composite: drop_execute
//
// Rule under test
//   Name:     Drop and execute new binary in container
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A process inside a container executing a binary that is not part
//             of the container image's base layer, i.e. one that resides in
//             the writable overlay upper layer.
//
// Behavior
//   1. Copy /opt/coverage/helper to /tmp/lab-helper with mode 0700.
//   2. Execute /tmp/lab-helper and read its output.
//   3. Remove /tmp/lab-helper.
//
// Remarks
//   Relies on the container runtime using overlayfs so the dropped binary
//   resides in the writable upper layer.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("drop_execute") {
		return
	}
	process.ExecuteHelper("/tmp/lab-helper", false)
	fmt.Print("CASE_OK drop_execute\n")
}
