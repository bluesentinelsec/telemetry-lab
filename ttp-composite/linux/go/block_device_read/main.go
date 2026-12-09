// TTP composite: block_device_read
//
// Rule under test
//   Name:     Privileged Container Device Access
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A process inside a container opening a raw block device for
//             reading or writing (a path starting with /dev/sd, /dev/nvme,
//             /dev/vd, or /dev/xvd, or /dev/mem or /dev/kmem).
//
// Behavior
//   1. Open the block device /dev/vdb for reading.
//   2. Read its first bytes and compare them to the fixture payload.
//
// Remarks
//   The harness backs /dev/vdb with a read-only loop device over a fixture
//   image, not a real disk.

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
