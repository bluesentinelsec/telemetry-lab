// Target rule: DB program spawned process
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("db_server_child") {
		return
	}
	// Runs as a database server (a runtime-staged copy named mysqld) and starts a child.
	process.RunHelper("/opt/coverage/helper", []string{"helper"})
	fmt.Print("CASE_OK db_server_child\n")
}
