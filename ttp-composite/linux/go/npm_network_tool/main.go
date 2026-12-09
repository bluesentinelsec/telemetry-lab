// TTP composite: npm_network_tool
//
// Rule under test
//   Name:     Network Tool Executed During NPM Package Install
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: Execution of a network tool inside a container that has an npm,
//             yarn, pnpm or bun package manager among its process ancestors.
//
// Behavior
//   1. Execute /usr/bin/ncat --recv-only 198.18.0.1 4445 and read the fixture
//      payload it prints.
//
// Remarks
//   The npm ancestry required by the rule is provided by the harness, which
//   launches this binary through a local npm package lifecycle; the program
//   itself only runs ncat. Relies on a fixture peer at 198.18.0.1:4445.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("npm_network_tool") {
		return
	}
	cmd := exec.Command("/usr/bin/ncat", "--recv-only", "198.18.0.1", "4445")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "telemetry-lab-fixture\n", "utility output")
	fmt.Print("CASE_OK npm_network_tool\n")
}
