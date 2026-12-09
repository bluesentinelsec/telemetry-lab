// TTP composite: k8s_client
//
// Rule under test
//   Name:     Kubernetes Client Tool Launched in Container
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: Execution of a process named docker, kubectl or crictl inside a
//             container.
//
// Behavior
//   1. Execute /usr/bin/docker --version.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os/exec"
	"strings"
)

func main() {
	if !fixture.Begin("k8s_client") {
		return
	}
	cmd := exec.Command("/usr/bin/docker", "--version")
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(strings.HasPrefix(string(data), "Docker version "), "utility output")
	fmt.Print("CASE_OK k8s_client\n")
}
