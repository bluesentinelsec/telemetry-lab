// TTP primitive: process_exec
//
//   Run a no-op executable directly, without a shell. spawn always creates
//   a child and on Windows runs a command through the interpreter.
//
// Behavior
//   1. Linux: resolve true on PATH and replace this process image with it.
//      The PID stays the same and no child is created.
//   2. Windows: launch the supplied absolute path to the fixed C UCRT empty.exe
//      as one child and wait for it. Windows creates a new PID.
//   3. Exit zero on success and nonzero on launch or target failure.
//
// Remarks
//   Uses os/exec. anchor_cgo.go preserves the cgo axis.

package main

import (
	"os"
	"os/exec"
)

func main() {
	if len(os.Args) != 2 || exec.Command(os.Args[1]).Run() != nil {
		os.Exit(1)
	}
}
