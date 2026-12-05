// Target rule: Detect crypto miners using the Stratum protocol
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("stratum_miner") {
		return
	}
	// Start the fixed benign helper with a miner's Stratum pool arguments.
	process.RunHelper("/opt/coverage/helper", []string{"helper", "--url",
		"stratum+tcp://pool.telemetry-lab.invalid:3333", "--user", "telemetry-lab"})
	fmt.Print("CASE_OK stratum_miner\n")
}
