// TTP composite: namespace_external_connect
//
// Rule under test
//   Name:     Network Connection outside Local Subnet
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A network connection by a container whose pod namespace is
//             listed as restricted to the local subnet, to a peer outside that
//             subnet.
//
// Behavior
//   1. Connect to 198.18.0.1:4445 and read the fixture payload.
//
// Remarks
//   Depends on the harness: the container must be labelled with the
//   telemetry-lab pod namespace (restricted to the local subnet by lab
//   configuration) and a fixture peer must serve the payload at
//   198.18.0.1:4445.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"io"
	"net"
)

func main() {
	if !fixture.Begin("namespace_external_connect") {
		return
	}
	// From a pod in a namespace restricted to the local subnet, connect to an address
	// outside RFC 1918 space (an isolated fixture peer) and receive the payload.
	// io.ReadFull reads the connection through the runtime poller, as Go code
	// naturally does; it is kept even where the kernel calls differ from the C
	// reference's recv.
	conn, err := net.Dial("tcp4", "198.18.0.1:4445")
	fixture.Must(err)
	buf := make([]byte, len(fixture.Payload))
	_, err = io.ReadFull(conn, buf)
	fixture.Must(err)
	fixture.Must(conn.Close())
	fixture.Check(string(buf) == fixture.Payload, "payload contents")
	fmt.Print("CASE_OK namespace_external_connect\n")
}
