// TTP composite: package_manager_query
//
// Rule under test
//   Name:     Launch Package Management Process in Container
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: Execution of a package-management binary (such as dpkg or apt)
//             inside a container by a user other than _apt.
//
// Behavior
//   1. Execute /usr/bin/dpkg --print-architecture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
)

func main() {
	if !fixture.Begin("package_manager_query") {
		return
	}
	cmd := exec.Command("/usr/bin/dpkg", "--print-architecture")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(string(data) == "amd64\n", "utility output")
	fmt.Printf("CASE_OK package_manager_query\n")
}
