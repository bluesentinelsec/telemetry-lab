// TTP composite: udp_exchange
//
// Rule under test
//   Name:     Unexpected UDP Traffic
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: UDP network traffic (inbound or outbound) on a port that is not
//             in the expected-UDP-ports list.
//
// Behavior
//   1. Bind a UDP socket to 198.18.0.1:44445.
//   2. Connect a second UDP socket to it, send the payload, and receive it on
//      the bound socket.
//
// Remarks
//   Both endpoints run in the same program using the lab address 198.18.0.1;
//   port 44445 is outside the expected-UDP-ports list.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/network"
)

func main() {
	if !fixture.Begin("udp_exchange") {
		return
	}
	network.UDP()
	fmt.Print("CASE_OK udp_exchange\n")
}
