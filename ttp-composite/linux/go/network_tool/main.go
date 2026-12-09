// TTP composite: network_tool
//
// Rule under test
//   Name:     Launch Suspicious Network Tool in Container
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: Execution of a suspicious network tool (nc, ncat, nmap, socat,
//             tcpdump, telnet, etc.) inside a container.
//
// Behavior
//   1. Execute /usr/bin/ncat --recv-only 198.18.0.1 4445 and read the fixture
//      payload it prints.
//
// Remarks
//   Relies on a fixture peer at 198.18.0.1:4445 serving the payload.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("network_tool") {
		return
	}
	cmd := exec.Command("/usr/bin/ncat", "--recv-only", "198.18.0.1", "4445")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "telemetry-lab-fixture\n", "utility output")
	fmt.Print("CASE_OK network_tool\n")
}
