// TTP composite: glibc_tunable_child
//
// Rule under test
//   Name:     Potential Local Privilege Escalation via Environment Variables
//             Misuse
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A process spawned with the GLIBC_TUNABLES environment variable
//             present in its environment.
//
// Behavior
//   1. Execute /opt/coverage/helper with the environment variable
//      GLIBC_TUNABLES=glibc.malloc.trim_threshold=131072 set, and read its
//      output.
//
// Remarks
//   Exercises only the environment-variable predicate, not the glibc CVE.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
	"os/exec"
)

func main() {
	if !fixture.Begin("glibc_tunable_child") {
		return
	}
	cmd := exec.Command("/opt/coverage/helper")
	cmd.Env = append(os.Environ(), "GLIBC_TUNABLES=glibc.malloc.trim_threshold=131072")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "HELPER_OK\n", "utility output")
	fmt.Printf("CASE_OK glibc_tunable_child\n")
}
