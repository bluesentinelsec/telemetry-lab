// TTP composite: traversal_read
//
// Rule under test
//   Name:     Directory traversal monitored file read
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A monitored file (such as one under /etc, a .ssh directory, or
//             id_rsa) is opened for reading through a path containing at least
//             two "../" traversal components, by a process whose parent is not
//             a shell.
//
// Behavior
//   1. Open /tmp/lab/../../etc/shadow for reading, preserving the traversal
//      components in the path, and read its contents.
//
// Remarks
//   The raw path keeps both "./" components so the rule's traversal predicate
//   matches; /etc/shadow is a harness-prepared fixture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("traversal_read") {
		return
	}
	files.Read("/tmp/lab/../../etc/shadow")
	fmt.Print("CASE_OK traversal_read\n")
}
