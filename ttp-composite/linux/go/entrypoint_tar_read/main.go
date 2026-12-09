// TTP composite: entrypoint_tar_read
//
// Rule under test
//   Name:     Exfiltrating Artifacts via Kubernetes Control Plane
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A process named tar reading files inside a container when it is
//             the container's entry-point process and has no controlling
//             terminal (the shape of kubectl cp).
//
// Behavior
//   1. Replace the process image with /usr/bin/tar running tar -cf
//      /tmp/lab/exfil.tar -C /tmp/lab transfer, reading every file under
//      /tmp/lab/transfer.
//
// Remarks
//   The harness runs this program as the container's entry-point process with
//   no controlling terminal; it execs tar in place so tar inherits that
//   context, which the rule requires.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
	"syscall"
)

func main() {
	if !fixture.Begin("entrypoint_tar_read") {
		return
	}
	// Become tar in place, as `kubectl cp` does through the container runtime, and archive
	// the fixture directory. tar's exit status is this program's; zero proves every file
	// was read. The marker precedes the exec because nothing runs after it (fmt.Print is
	// unbuffered, so nothing is left to flush).
	fmt.Print("CASE_OK entrypoint_tar_read\n")
	err := syscall.Exec("/usr/bin/tar",
		[]string{"tar", "-cf", "/tmp/lab/exfil.tar", "-C", "/tmp/lab", "transfer"}, os.Environ())
	fixture.Must(err)
	panic("exec returned")
}
