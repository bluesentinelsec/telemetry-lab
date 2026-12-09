// TTP composite: netcat_exec
//
// Rule under test
//   Name:     Netcat Remote Code Execution in Container
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: Execution of ncat inside a container with a command-execution
//             argument (--exec, --sh-exec, --exec, -e, -c or --lua-exec), or
//             nc with -e or -c.
//
// Behavior
//   1. Execute /usr/bin/ncat --exec "/usr/bin/printf NETCAT_OK" 198.18.0.1
//      4444.
//
// Remarks
//   Relies on a fixture peer at 198.18.0.1:4444 that records the received
//   NETCAT_OK marker to /tmp/lab/received.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
	"os/exec"
)

func main() {
	if !fixture.Begin("netcat_exec") {
		return
	}
	cmd := exec.Command("/usr/bin/ncat", "--exec", "/usr/bin/printf NETCAT_OK", "198.18.0.1", "4444")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "", "utility output")
	got, err := os.ReadFile("/tmp/lab/received")
	fixture.Must(err)
	fixture.Check(string(got) == "NETCAT_OK", "fixture bytes")
	fmt.Print("CASE_OK netcat_exec\n")
}
