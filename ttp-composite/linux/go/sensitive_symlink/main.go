// TTP composite: sensitive_symlink
//
// Rule under test
//   Name:     Create Symlink Over Sensitive Files
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A symbolic link is created pointing at one of a curated set of
//             sensitive files or directories (such as /etc/shadow).
//
// Behavior
//   1. Create a symbolic link at /tmp/lab/link pointing to /etc/shadow, then
//      remove it.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("sensitive_symlink") {
		return
	}
	fixture.Must(os.Symlink("/etc/shadow", "/tmp/lab/link"))
	target, err := os.Readlink("/tmp/lab/link")
	fixture.Must(err)
	fixture.Check(target == "/etc/shadow", "symlink target")
	fixture.Must(os.Remove("/tmp/lab/link"))
	fmt.Print("CASE_OK sensitive_symlink\n")
}
