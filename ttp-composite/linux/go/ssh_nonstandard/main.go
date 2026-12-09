// TTP composite: ssh_nonstandard
//
// Rule under test
//   Name:     Disallowed SSH Connection Non Standard Port
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: An outbound TCP connection by a process whose executable name
//             ends in "ssh", to a server port in the non-standard-SSH list
//             (80, 8080, 88, 443, 8443, 53, 4444).
//
// Behavior
//   1. Execute /usr/bin/ssh with identity /tmp/lab/sshkey and
//      UserKnownHostsFile /tmp/lab/known_hosts, connecting to
//      labfixture@198.18.0.1 on port 4444 and running the remote command
//      /usr/bin/printf SSH_OK.
//
// Remarks
//   Relies on a harness fixture sshd listening on 198.18.0.1:4444 and on the
//   client key and known_hosts staged by the harness. 198.18.0.1 is a
//   non-loopback benchmarking address inside the container's network
//   namespace.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("ssh_nonstandard") {
		return
	}
	cmd := exec.Command("/usr/bin/ssh", "-F", "/dev/null", "-i", "/tmp/lab/sshkey", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "UserKnownHostsFile=/tmp/lab/known_hosts", "-p", "4444", "labfixture@198.18.0.1", "/usr/bin/printf SSH_OK")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "SSH_OK", "utility output")
	fmt.Print("CASE_OK ssh_nonstandard\n")
}
