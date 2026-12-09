// TTP composite: sensitive_hardlink
//
// Rule under test
//   Name:     Create Hardlink Over Sensitive Files
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A hard link is created whose target is one of a curated set of
//             sensitive files (such as /etc/shadow).
//
// Behavior
//   1. Create a hard link at /tmp/lab/hard pointing to /etc/shadow.
//   2. Verify the link and target share the same device and inode, then remove
//      the link.
//
// Remarks
//   /etc/shadow is a harness-prepared fixture; link and target are on the same
//   filesystem (both under the container root).

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("sensitive_hardlink") {
		return
	}
	fixture.Must(os.Link("/etc/shadow", "/tmp/lab/hard"))
	a, err := os.Stat("/etc/shadow")
	fixture.Must(err)
	b, err := os.Stat("/tmp/lab/hard")
	fixture.Must(err)
	fixture.Check(os.SameFile(a, b), "same inode")
	fixture.Must(os.Remove("/tmp/lab/hard"))
	fmt.Print("CASE_OK sensitive_hardlink\n")
}
