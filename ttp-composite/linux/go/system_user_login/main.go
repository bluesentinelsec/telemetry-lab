// Target rule: System user interactive
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("system_user_login") {
		return
	}
	// As the daemon system account (uid/gid 1), start the login program. Without a
	// terminal and root privileges login refuses; the measured behavior is its start.
	_, status := process.Spawn("/bin/login", []string{"login"}, 1)
	fixture.Check(status != 0, "login refusal")
	fmt.Print("CASE_OK system_user_login\n")
}
