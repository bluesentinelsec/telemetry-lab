// TTP composite: host_path_read
//
// Rule under test
//   Name:     Container Access to Host Sensitive Paths
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A process inside a container opening a path under /host/,
//             /rootfs/, or /hostfs/ for reading or writing.
//
// Behavior
//   1. Open /host/telemetry-lab/fixture for reading and compare its bytes to
//      the fixture payload.
//
// Remarks
//   The path is a read-only bind mount of a host fixture provided by the
//   harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("host_path_read") {
		return
	}
	files.Read("/host/telemetry-lab/fixture")
	fmt.Printf("CASE_OK host_path_read\n")
}
