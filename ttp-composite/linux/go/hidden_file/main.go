// TTP composite: hidden_file
//
// Rule under test
//   Name:     Create Hidden Files or Directories
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A hidden file or directory being created (a file opened with
//             O_CREAT, or a mkdir or rename, whose path contains a /.-prefixed
//             component), outside stock-excluded hidden directories.
//
// Behavior
//   1. Create /tmp/lab/.hidden-fixture with open(O_CREAT|O_EXCL) and write the
//      fixture payload.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("hidden_file") {
		return
	}
	fixture.Must(os.WriteFile("/tmp/lab/.hidden-fixture", []byte(fixture.Payload), 0600))
	b, e := os.ReadFile("/tmp/lab/.hidden-fixture")
	fixture.Must(e)
	fixture.Check(string(b) == fixture.Payload, "bytes")
	fmt.Print("CASE_OK hidden_file\n")
}
