// TTP composite: remote_copy
//
// Rule under test
//   Name:     Launch Remote File Copy Tools in Container
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: Execution of a remote file-copy tool (rsync, scp, sftp or dcp)
//             inside a container.
//
// Behavior
//   1. Execute /usr/bin/rsync --port=1873 rsync://198.18.0.1/fixture/payload
//      /tmp/lab/transferred and verify the transferred content.
//
// Remarks
//   Relies on a fixture rsync daemon at 198.18.0.1:1873.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
	"os/exec"
)

func main() {
	if !fixture.Begin("remote_copy") {
		return
	}
	cmd := exec.Command("/usr/bin/rsync", "--port=1873", "rsync://198.18.0.1/fixture/payload", "/tmp/lab/transferred")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "", "utility output")
	got, err := os.ReadFile("/tmp/lab/transferred")
	fixture.Must(err)
	fixture.Check(string(got) == "telemetry-lab-fixture\n", "fixture bytes")
	fmt.Print("CASE_OK remote_copy\n")
}
