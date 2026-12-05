// Target rule: GPU Management Tool Run in Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
