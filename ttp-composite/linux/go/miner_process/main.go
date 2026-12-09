// TTP composite: miner_process
//
// Rule under test
//   Name:     Known Cryptominer Process Executed
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: Execution of a process whose name matches a known cryptominer
//             binary (such as xmrig).
//
// Behavior
//   1. Execute /opt/lab-victim/xmrig and require its HELPER_OK output.
//
// Remarks
//   The xmrig binary is the benign lab helper staged at /opt/lab-victim/xmrig
//   by the harness; it only prints HELPER_OK.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("miner_process") {
		return
	}
	// Run the benign helper, staged before capture under a known miner's name.
	process.RunHelper("/opt/lab-victim/xmrig", []string{"xmrig"})
	fmt.Print("CASE_OK miner_process\n")
}
