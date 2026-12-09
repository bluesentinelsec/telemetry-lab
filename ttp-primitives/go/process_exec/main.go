// TTP primitive: process_exec
//
//   Replace the current process image with a no-op program, exercising the
//   execve telemetry path without process creation.
//
// Behavior
//   1. Locate the program true through the PATH environment variable.
//   2. Replace the current process image with it by execve, passing the single
//      argument "true"; no new process is created.
//   3. Exit with the status of true (0), or exit 1 if the exec fails.
//
// Remarks
//   Linux only: Windows has no operation that replaces a process image in
//   place, so the primitive is not built there. Resolves the path itself with
//   exec.LookPath, then calls syscall.Exec once with the resolved path and the
//   current environment. Go performs the exec through direct system calls
//   without the C runtime, so anchor_cgo.go imports cgo to make the
//   CGO_ENABLED=1 build link the platform C runtime.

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
