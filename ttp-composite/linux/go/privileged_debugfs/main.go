// TTP composite: privileged_debugfs
//
// Rule under test
//   Name:     Debugfs Launched in Privileged Container
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: Execution of debugfs inside a privileged container.
//
// Behavior
//   1. Execute /usr/sbin/debugfs -R "cat /marker" /tmp/lab/filesystem.img and
//      read the fixture payload it prints.
//
// Remarks
//   Requires a privileged container and the filesystem-image fixture
//   /tmp/lab/filesystem.img, both prepared by the harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("privileged_debugfs") {
		return
	}
	cmd := exec.Command("/usr/sbin/debugfs", "-R", "cat /marker", "/tmp/lab/filesystem.img")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "telemetry-lab-fixture\n", "utility output")
	fmt.Print("CASE_OK privileged_debugfs\n")
}
