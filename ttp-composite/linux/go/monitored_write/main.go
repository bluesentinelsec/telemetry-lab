// TTP composite: monitored_write
//
// Rule under test
//   Name:     Write below monitored dir
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: Opening a file for writing below a monitored system directory
//             such as /boot, /lib, /usr/lib, /usr/local/bin or /root/.ssh.
//
// Behavior
//   1. Open /boot/lab_fixture with O_WRONLY, O_CREAT and O_TRUNC and write the
//      fixture payload.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("monitored_write") {
		return
	}
	files.Write("/boot/lab_fixture")
	fmt.Print("CASE_OK monitored_write\n")
}
