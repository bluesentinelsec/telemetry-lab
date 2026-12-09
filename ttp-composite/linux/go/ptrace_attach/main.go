// TTP composite: ptrace_attach
//
// Rule under test
//   Name:     PTRACE attached to process
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A PTRACE_ATTACH (or ptrace code-injection) operation against a
//             process.
//
// Behavior
//   1. Spawn a child process.
//   2. Call ptrace(PTRACE_ATTACH) on it and wait for the tracing stop.
//   3. Call ptrace(PTRACE_DETACH) and terminate the child with SIGTERM.
//
// Remarks
//   C, C++ and Rust fork a child that only calls pause(); Go instead runs
//   /bin/sleep as the traced child because its runtime cannot safely fork a
//   bare child, so the Go child additionally performs an execve.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("ptrace_attach") {
		return
	}
	process.Attach()
	fmt.Print("CASE_OK ptrace_attach\n")
}
