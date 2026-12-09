// TTP composite: metadata_cloud
//
// Rule under test
//   Name:     Contact cloud metadata service from container
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: An outbound connection from a process inside a container to the
//             cloud instance metadata address 169.254.169.254.
//
// Behavior
//   1. Bind a TCP listener on 169.254.169.254:80 and connect to it, exchanging
//      the fixture payload in both directions.
//
// Remarks
//   The 169.254.169.254 endpoint is the program's own in-container listener;
//   no real cloud metadata service is contacted.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/network"
)

func main() {
	if !fixture.Begin("metadata_cloud") {
		return
	}
	network.Metadata()
	fmt.Print("CASE_OK metadata_cloud\n")
}
