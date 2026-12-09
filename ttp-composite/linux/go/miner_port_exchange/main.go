// TTP composite: miner_port_exchange
//
// Rule under test
//   Name:     Detect outbound connections to common miner pool ports
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: An outbound connection (connect/sendto/sendmsg) to a destination
//             that is neither loopback nor an RFC 1918 address, on one of the
//             known cryptomining pool ports (here 3333).
//
// Behavior
//   1. Bind a TCP listener on 198.18.0.1:3333 and connect to it, exchanging
//      the fixture payload in both directions.
//
// Remarks
//   198.18.0.1 is a benchmarking address (non-loopback, non-RFC1918) served by
//   the program's own listener; no real miner pool is contacted.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"io"
	"net"
	"time"
)

func main() {
	if !fixture.Begin("miner_port_exchange") {
		return
	}
	ln, err := net.Listen("tcp4", "198.18.0.1:3333")
	fixture.Must(err)
	defer ln.Close()
	cli, err := net.DialTimeout("tcp4", ln.Addr().String(), 3*time.Second)
	fixture.Must(err)
	defer cli.Close()
	srv, err := ln.Accept()
	fixture.Must(err)
	defer srv.Close()
	fixture.Must(cli.SetDeadline(time.Now().Add(3 * time.Second)))
	fixture.Must(srv.SetDeadline(time.Now().Add(3 * time.Second)))
	_, err = io.WriteString(cli, fixture.Payload)
	fixture.Must(err)
	b := make([]byte, len(fixture.Payload))
	_, err = io.ReadFull(srv, b)
	fixture.Must(err)
	fixture.Check(string(b) == fixture.Payload, "peer bytes")
	_, err = srv.Write(b)
	fixture.Must(err)
	_, err = io.ReadFull(cli, b)
	fixture.Must(err)
	fixture.Check(string(b) == fixture.Payload, "echo bytes")
	fmt.Print("CASE_OK miner_port_exchange\n")
}
