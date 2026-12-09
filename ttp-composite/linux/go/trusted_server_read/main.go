// TTP composite: trusted_server_read
//
// Rule under test
//   Name:     Read sensitive file trusted after startup
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A trusted server process (such as nginx), more than five seconds
//             after it started and not sshd, opens a sensitive file (such as
//             /etc/shadow) for reading.
//
// Behavior
//   1. Sleep for six seconds so the process is older than five seconds.
//   2. Open /etc/shadow for reading and verify its contents.
//
// Remarks
//   The program runs from a byte-identical copy staged under the name nginx on
//   a private tmpfs; /etc/shadow is a harness-prepared fixture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"time"
)

func main() {
	if !fixture.Begin("trusted_server_read") {
		return
	}
	// Runs as a web server (a runtime-staged copy named nginx). After more than five
	// seconds of uptime, read the sensitive shadow fixture.
	time.Sleep(6 * time.Second)
	files.Read("/etc/shadow")
	fmt.Print("CASE_OK trusted_server_read\n")
}
