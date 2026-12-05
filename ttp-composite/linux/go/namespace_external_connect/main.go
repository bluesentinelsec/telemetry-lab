// Target rule: Network Connection outside Local Subnet
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
