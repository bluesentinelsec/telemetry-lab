// TTP composite: proc_environ
//
// Rule under test
//   Name:     Read environment variable from /proc files
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: Opening a /proc/<pid>/environ file for reading by a process
//             inside a container.
//
// Behavior
//   1. Open /proc/self/environ and read it, confirming it contains
//      TELEMETRY_LAB_FIXTURE=1.

package main

import (
	"bytes"
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("proc_environ") {
		return
	}
	data, err := os.ReadFile("/proc/self/environ")
	fixture.Must(err)
	fixture.Check(bytes.Contains(data, []byte("TELEMETRY_LAB_FIXTURE=1")), "fixture environment")
	fmt.Print("CASE_OK proc_environ\n")
}
