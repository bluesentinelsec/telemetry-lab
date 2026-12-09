// TTP composite: cron_write
//
// Rule under test
//   Name:     Schedule Cron Jobs
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A file whose path starts with /etc/cron opened for writing, or a
//             process named crontab being spawned.
//
// Behavior
//   1. Create and write the fixture payload to /etc/cron.d/lab_fixture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("cron_write") {
		return
	}
	files.Write("/etc/cron.d/lab_fixture")
	fmt.Print("CASE_OK cron_write\n")
}
