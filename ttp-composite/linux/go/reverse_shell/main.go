// TTP composite: reverse_shell
//
// Rule under test
//   Name:     Redirect STDOUT/STDIN to Network Connection in Container
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A dup of file descriptor 0, 1 or 2 onto a network (IPv4 or IPv6)
//             socket, by a process inside a container.
//
// Behavior
//   1. Listen on 127.0.0.1:4444.
//   2. Fork a child that connects to the listener, duplicates the socket onto
//      stdin, stdout and stderr, and executes /bin/sh.
//   3. Send "printf 'SHELL_OK'; exit" through the socket and read the reply
//      back.
//
// Remarks
//   The connection is loopback only. The Go version passes the connection to
//   os/exec, which relays the shell's standard streams through pipes instead
//   of duplicating the socket onto them, so the dup event this rule keys on
//   does not occur in the Go build.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/network"
)

func main() {
	if !fixture.Begin("reverse_shell") {
		return
	}
	network.ReverseShell()
	fmt.Print("CASE_OK reverse_shell\n")
}
