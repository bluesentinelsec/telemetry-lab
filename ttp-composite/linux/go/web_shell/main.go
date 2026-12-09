// TTP composite: web_shell
//
// Rule under test
//   Name:     Web Server Spawned Shell
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A web-server process spawns a shell (sh, bash, etc.), excluding
//             command lines beginning "sh -c /usr/bin" or containing
//             healthcheck.
//
// Behavior
//   1. Execute /bin/sh -c "printf 'SHELL_OK\n'" and read its output.
//
// Remarks
//   The program runs as an Apache CGI executable, so its parent is the web
//   server.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("web_shell") {
		return
	}
	cmd := exec.Command("/bin/sh", "-c", "printf 'SHELL_OK\\n'")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "SHELL_OK\n", "utility output")
	fmt.Print("CASE_OK web_shell\n")
}
