// TTP composite: sudoedit_escalation
//
// Rule under test
//   Name:     Sudo Potential Privilege Escalation
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A user whose login uid is not 0 runs sudo or sudoedit with -s,
//             -i or --login and an argument that contains "\ " or ends with a
//             backslash (the CVE-2021-3156 argument shape).
//
// Behavior
//   1. As uid and gid 2000, execute /usr/bin/sudoedit with arguments -s and
//      "telemetry-lab\".
//
// Remarks
//   Runs as the unprivileged labfixture account (uid/gid 2000); the installed
//   sudo is patched and, without a terminal, refuses.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("sudoedit_escalation") {
		return
	}
	// As an unprivileged account, start sudoedit in shell mode with an argument ending in
	// a backslash (the CVE-2021-3156 argument shape). The installed sudo is patched and,
	// without a terminal for a password, refuses.
	_, status := process.Spawn("/usr/bin/sudoedit", []string{"sudoedit", "-s", "telemetry-lab\\"}, 2000)
	fixture.Check(status != 0, "sudoedit refusal")
	fmt.Print("CASE_OK sudoedit_escalation\n")
}
