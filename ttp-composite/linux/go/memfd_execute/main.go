// TTP composite: memfd_execute
//
// Rule under test
//   Name:     Fileless execution via memfd_create
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: Execution of a process whose executable image is backed by an
//             anonymous in-memory file created with memfd_create.
//
// Behavior
//   1. Create an anonymous in-memory file with memfd_create.
//   2. Copy the helper binary /opt/coverage/helper into it.
//   3. Execute the in-memory image and require its HELPER_OK output.
//
// Remarks
//   C and C++ execute the memfd directly with fexecve; Go and Rust have no
//   fexecve binding and instead execute it through /proc/self/fd/<n>, which
//   the kernel resolves back to the in-memory file.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("memfd_execute") {
		return
	}
	process.ExecuteHelper("", true)
	fmt.Print("CASE_OK memfd_execute\n")
}
