// TTP composite: log_truncate
//
// Rule under test
//   Name:     Clear Log Activities
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: Opening a file under /var/log (or a known log filename) for
//             writing with the O_TRUNC flag.
//
// Behavior
//   1. Open /var/log/lab.log with O_WRONLY and O_TRUNC, then close it.
//
// Remarks
//   The file is opened with O_TRUNC but not O_CREAT, so /var/log/lab.log must
//   be staged by the harness beforehand.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("log_truncate") {
		return
	}
	files.Truncate("/var/log/lab.log")
	fmt.Print("CASE_OK log_truncate\n")
}
