// Target rule: Backdoored library loaded into SSHD (CVE-2024-3094)
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/files"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("sshd_liblzma_read") {
		return
	}
	// Runs as sshd (a runtime-staged copy) and reads a placeholder file carrying the
	// backdoored liblzma version in its name. The placeholder is not a library.
	files.Read("/tmp/lab/liblzma.so.5.6.1")
	fmt.Print("CASE_OK sshd_liblzma_read\n")
}
