// TTP composite: packet_socket
//
// Rule under test
//   Name:     Packet socket created in container
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: Creation of an AF_PACKET socket by a process inside a container.
//
// Behavior
//   1. Create an AF_PACKET SOCK_RAW socket with protocol ETH_P_ALL, then close
//      it.
//
// Remarks
//   Requires CAP_NET_RAW, granted by the harness; the socket is closed
//   immediately and captures no traffic.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"golang.org/x/sys/unix"
)

func main() {
	if !fixture.Begin("packet_socket") {
		return
	}
	// ETH_P_ALL in network byte order, fixed Linux amd64 lab scope.
	fd, err := unix.Socket(unix.AF_PACKET, unix.SOCK_RAW, 0x0300)
	fixture.Must(err)
	fixture.Must(unix.Close(fd))
	fmt.Print("CASE_OK packet_socket\n")
}
