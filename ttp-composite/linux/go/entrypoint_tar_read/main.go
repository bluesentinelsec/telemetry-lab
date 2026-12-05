// Target rule: Exfiltrating Artifacts via Kubernetes Control Plane
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
