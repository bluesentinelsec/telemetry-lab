// Target rule: Privileged Container Device Access
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"io"
	"os"
)

func main() {
	if !fixture.Begin("block_device_read") {
		return
	}
	// Read the start of a block device passed into the container as /dev/vdb. The
	// harness backs it with a read-only loop device over a fixture image, never a
	// real disk.
	f, err := os.Open("/dev/vdb")
	fixture.Must(err)
	buf := make([]byte, len(fixture.Payload))
	_, err = io.ReadFull(f, buf)
	fixture.Must(err)
	fixture.Must(f.Close())
	fixture.Check(string(buf) == fixture.Payload, "device contents")
	fmt.Print("CASE_OK block_device_read\n")
}
