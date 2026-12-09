// TTP composite: web_child
//
// Rule under test
//   Name:     Web Server Spawned Suspicious Child Process
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A web-server process spawns a child process whose name is in the
//             suspicious-child list (curl, wget, nc, python, etc.) and is not
//             a shell.
//
// Behavior
//   1. Execute /usr/bin/curl -fsS --noproxy * http://198.18.0.1:18080/fixture
//      and read the response.
//
// Remarks
//   The program runs as an Apache CGI executable, so its parent is the web
//   server; relies on a harness HTTP fixture service at 198.18.0.1:18080.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("web_child") {
		return
	}
	cmd := exec.Command("/usr/bin/curl", "-fsS", "--noproxy", "*", "http://198.18.0.1:18080/fixture")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "telemetry-lab-fixture\n", "utility output")
	fmt.Print("CASE_OK web_child\n")
}
