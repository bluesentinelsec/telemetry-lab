// Target rule: Polkit Local Privilege Escalation Vulnerability (CVE-2021-4034)
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
