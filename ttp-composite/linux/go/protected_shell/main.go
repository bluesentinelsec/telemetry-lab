// TTP composite: protected_shell
//
// Rule under test
//   Name:     Run shell untrusted
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A shell process spawned below (descended from) a non-shell
//             application such as a web, database or mail server.
//
// Behavior
//   1. Execute /bin/sh -c "printf 'SHELL_OK\n'".
//
// Remarks
//   The untrusted ancestry the rule requires is supplied by the harness, which
//   launches this binary as a CGI executable under a real web server; the
//   program itself only spawns /bin/sh.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("protected_shell") {
		return
	}
	cmd := exec.Command("/bin/sh", "-c", "printf 'SHELL_OK\\n'")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "SHELL_OK\n", "utility output")
	fmt.Print("CASE_OK protected_shell\n")
}
