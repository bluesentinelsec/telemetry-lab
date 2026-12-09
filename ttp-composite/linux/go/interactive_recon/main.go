// TTP composite: interactive_recon
//
// Rule under test
//   Name:     Basic Interactive Reconnaissance
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A reconnaissance command (w, whoami, id, who, or uname) being
//             spawned with a controlling terminal and as its process-group
//             leader.
//
// Behavior
//   1. Execute /usr/bin/script -q -e -c 'exec /usr/bin/id -u' /dev/null, which
//      runs /usr/bin/id -u under a pseudo-terminal.
//
// Remarks
//   The id command runs with a controlling terminal and as process-group
//   leader because script allocates a pseudo-terminal; the rule requires both.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("interactive_recon") {
		return
	}
	cmd := exec.Command("/usr/bin/script", "-q", "-e", "-c", "exec /usr/bin/id -u", "/dev/null")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "0\r\n", "utility output")
	fmt.Print("CASE_OK interactive_recon\n")
}
