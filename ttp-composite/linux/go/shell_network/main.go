// TTP composite: shell_network
//
// Rule under test
//   Name:     System procs network activity
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A shell or system binary (here bash) sends or receives IP
//             network traffic.
//
// Behavior
//   1. Execute /bin/bash -c "exec 3<>/dev/tcp/198.18.0.1/4445; cat <&3",
//      opening a TCP connection to 198.18.0.1:4445 and reading the peer's
//      bytes.
//
// Remarks
//   Relies on a harness fixture peer listening on 198.18.0.1:4445 (a separate
//   container sharing the network namespace).

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("shell_network") {
		return
	}
	cmd := exec.Command("/bin/bash", "-c", "exec 3<>/dev/tcp/198.18.0.1/4445; cat <&3")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "telemetry-lab-fixture\n", "utility output")
	fmt.Print("CASE_OK shell_network\n")
}
