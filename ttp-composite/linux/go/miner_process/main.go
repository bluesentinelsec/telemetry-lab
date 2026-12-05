// Target rule: Known Cryptominer Process Executed
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
