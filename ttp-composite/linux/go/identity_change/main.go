// TTP composite: identity_change
//
// Rule under test
//   Name:     Non sudo setuid
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A setuid system call changing to a non-root user, by a process
//             whose user is not root and which is not a recognized
//             privilege-management binary such as sudo or su; inside a
//             container the acting user must be a known user.
//
// Behavior
//   1. Call setuid(2000), changing the process user id from 0 to 2000.
//   2. Confirm the resulting real and effective user ids are 2000.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
	"syscall"
)

func main() {
	if !fixture.Begin("identity_change") {
		return
	}
	fixture.Check(os.Getuid() == 0, "initial UID")
	fixture.Must(syscall.Setuid(2000))
	fixture.Check(os.Getuid() == 2000 && os.Geteuid() == 2000, "resulting UID")
	fmt.Print("CASE_OK identity_change\n")
}
