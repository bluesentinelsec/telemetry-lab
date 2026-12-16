// TTP primitive: spawn
//
//   Create one child process and wait for it to exit, exercising the
//   process-lifecycle telemetry family.
//   On Windows the child runs a command interpreter. process_exec instead
//   runs a fixed executable directly. On Linux spawn creates a child while
//   process_exec replaces the current image and keeps its PID.
//
// Behavior
//   1. Start a child process that runs a no-op command (true on Linux, cmd /c
//      exit on Windows).
//   2. Wait for the child to exit.
//   3. Exit 0 if the child exits with status 0, nonzero otherwise.
//
// Remarks
//   Uses os/exec to start the program directly, with no intermediate shell:
//   true on Linux, cmd with arguments /c exit on Windows. Go creates the child
//   through direct system calls without the C runtime, so anchor_cgo.go
//   imports cgo to make the CGO_ENABLED=1 build link the platform C runtime.

package main

import (
	"os"
	"os/exec"
	"runtime"
)

func main() {
	var cmd *exec.Cmd
	if runtime.GOOS == "windows" {
		cmd = exec.Command("cmd", "/c", "exit")
	} else {
		cmd = exec.Command("true")
	}
	if err := cmd.Run(); err != nil {
		os.Exit(1)
	}
}
