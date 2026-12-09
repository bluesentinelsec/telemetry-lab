// TTP composite: ingress_copy
//
// Rule under test
//   Name:     Launch Ingress Remote File Copy Tools in Container
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A remote file-copy tool being spawned inside a container: wget,
//             or curl invoked with an output flag such as -o or -O.
//
// Behavior
//   1. Execute /usr/bin/curl with -fsS --noproxy * to download
//      http://198.18.0.1:18080/fixture to /tmp/lab/downloaded.
//
// Remarks
//   The target is an isolated HTTP fixture served by the harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
	"os/exec"
)

func main() {
	if !fixture.Begin("ingress_copy") {
		return
	}
	cmd := exec.Command("/usr/bin/curl", "-fsS", "--noproxy", "*", "http://198.18.0.1:18080/fixture", "-o", "/tmp/lab/downloaded")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "", "utility output")
	got, err := os.ReadFile("/tmp/lab/downloaded")
	fixture.Must(err)
	fixture.Check(string(got) == "telemetry-lab-fixture\n", "fixture bytes")
	fmt.Print("CASE_OK ingress_copy\n")
}
