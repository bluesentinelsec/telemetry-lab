// TTP composite: privileged_mount
//
// Rule under test
//   Name:     Mount Launched in Privileged Container
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: Execution of the mount binary inside a privileged container.
//
// Behavior
//   1. Execute /usr/bin/mount --bind /tmp/lab/mount-source
//      /tmp/lab/mount-target.
//
// Remarks
//   Requires a privileged container; it bind-mounts a container-owned fixture
//   directory (/tmp/lab/mount-source), never a host resource.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
	"os/exec"
)

func main() {
	if !fixture.Begin("privileged_mount") {
		return
	}
	cmd := exec.Command("/usr/bin/mount", "--bind", "/tmp/lab/mount-source", "/tmp/lab/mount-target")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "", "utility output")
	got, err := os.ReadFile("/tmp/lab/mount-target/payload")
	fixture.Must(err)
	fixture.Check(string(got) == "telemetry-lab-fixture\n", "fixture bytes")
	fmt.Print("CASE_OK privileged_mount\n")
}
