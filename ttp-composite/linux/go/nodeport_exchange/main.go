// TTP composite: nodeport_exchange
//
// Rule under test
//   Name:     Unexpected K8s NodePort Connection
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A network connection by a process inside a container whose
//             server-side port falls in the Kubernetes NodePort range
//             30000-32767.
//
// Behavior
//   1. Bind a TCP listener on 198.18.0.1:30080 and connect to it, exchanging
//      the fixture payload in both directions.
//
// Remarks
//   198.18.0.1:30080 is served by the program's own listener; no Kubernetes
//   service is involved. The rule keys only on the server port being in the
//   NodePort range.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"io"
	"net"
	"time"
)

func main() {
	if !fixture.Begin("nodeport_exchange") {
		return
	}
	ln, err := net.Listen("tcp4", "198.18.0.1:30080")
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
	fmt.Print("CASE_OK nodeport_exchange\n")
}
