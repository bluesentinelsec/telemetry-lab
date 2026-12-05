// Target rule: Sudo Potential Privilege Escalation
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
