// TTP composite: gpu_tool_execution
//
// Rule under test
//   Name:     GPU Management Tool Run in Container
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A process whose name is a GPU management tool (such as
//             nvidia-smi or rocm-smi) being spawned inside a container.
//
// Behavior
//   1. Execute /opt/lab-victim/nvidia-smi and read its output.
//
// Remarks
//   The file is the benign helper staged by the harness as nvidia-smi so the
//   process name matches the GPU-tool list.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("gpu_tool_execution") {
		return
	}
	// Run the benign helper, staged before capture as the GPU management tool.
	process.RunHelper("/opt/lab-victim/nvidia-smi", []string{"nvidia-smi"})
	fmt.Print("CASE_OK gpu_tool_execution\n")
}
