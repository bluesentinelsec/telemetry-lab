// TTP composite: history_truncate
//
// Rule under test
//   Name:     Delete or rename shell history
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A shell history file being deleted, renamed, or truncated, by a
//             process that is not a docker binary.
//
// Behavior
//   1. Open /root/.bash_history for writing with truncation, emptying it.
//
// Remarks
//   Relies on the fixture history file /root/.bash_history prepared by the
//   harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("history_truncate") {
		return
	}
	files.Truncate("/root/.bash_history")
	fmt.Print("CASE_OK history_truncate\n")
}
