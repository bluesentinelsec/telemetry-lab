// TTP composite: ptrace_traceme
//
// Rule under test
//   Name:     PTRACE anti-debug attempt
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A ptrace syscall carrying the PTRACE_TRACEME request.
//
// Behavior
//   1. Fork a child that calls ptrace(PTRACE_TRACEME).
//
// Remarks
//   C, C++ and Rust fork a child that calls PTRACE_TRACEME and exits; Go
//   issues PTRACE_TRACEME through its fork/exec path and then execs the lab
//   helper, so the Go child additionally performs an execve.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("ptrace_traceme") {
		return
	}
	process.TraceMe()
	fmt.Print("CASE_OK ptrace_traceme\n")
}
