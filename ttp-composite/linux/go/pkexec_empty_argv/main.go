// TTP composite: pkexec_empty_argv
//
// Rule under test
//   Name:     Polkit Local Privilege Escalation Vulnerability (CVE-2021-4034)
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: Execution of pkexec with an empty argument vector by a user
//             whose login uid is not 0.
//
// Behavior
//   1. Execute /usr/bin/pkexec with an empty argument vector (argc 0),
//      dropping to uid and gid 2000.
//
// Remarks
//   Runs as the unprivileged labfixture uid/gid 2000; the installed pkexec is
//   patched against CVE-2021-4034 and exits nonzero.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("pkexec_empty_argv") {
		return
	}
	// As an unprivileged account, execute pkexec with an empty argument vector (the
	// CVE-2021-4034 shape). The installed polkit is patched and exits.
	status := process.SpawnEmptyArgv("/usr/bin/pkexec", 2000)
	fixture.Check(status != 0, "pkexec refusal")
	fmt.Print("CASE_OK pkexec_empty_argv\n")
}
