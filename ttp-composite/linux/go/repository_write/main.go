// TTP composite: repository_write
//
// Rule under test
//   Name:     Update Package Repository
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A non-package-manager process opens a package-repository
//             configuration file (such as one under /etc/apt/sources.list.d/)
//             for writing.
//
// Behavior
//   1. Open /etc/apt/sources.list.d/lab.list for writing and write the payload
//      bytes.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("repository_write") {
		return
	}
	files.Write("/etc/apt/sources.list.d/lab.list")
	fmt.Print("CASE_OK repository_write\n")
}
