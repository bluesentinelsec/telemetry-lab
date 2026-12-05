// Target rule: Read sensitive file trusted after startup
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
