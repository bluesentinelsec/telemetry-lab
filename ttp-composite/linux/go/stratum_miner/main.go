// TTP composite: stratum_miner
//
// Rule under test
//   Name:     Detect crypto miners using the Stratum protocol
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A process is launched whose command line contains a Stratum
//             mining-pool URL (stratum+tcp, stratum2+tcp, stratum+ssl or
//             stratum2+ssl).
//
// Behavior
//   1. Execute /opt/coverage/helper with arguments --url
//      stratum+tcp://pool.telemetry-lab.invalid:3333 --user telemetry-lab.
//
// Remarks
//   /opt/coverage/helper is the fixed benign lab helper; only its command-line
//   arguments carry the Stratum URL.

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
