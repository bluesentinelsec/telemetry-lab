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
//   Uses LookPath and syscall.Exec. anchor_cgo.go preserves the cgo axis.

//go:build linux

package main

import (
	"os"
	"os/exec"
	"syscall"
)

func main() {
	p, err := exec.LookPath("true")
	if err != nil {
		os.Exit(1)
	}
	// syscall.Exec replaces this image; on success it never returns and the
	// exit status of `true` (0) becomes the primitive's.
	if err := syscall.Exec(p, []string{"true"}, os.Environ()); err != nil {
		os.Exit(1)
	}
}
