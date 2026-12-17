// TTP primitive: spawn
//
//   Start one shell child and wait for it. process_exec runs an executable
//   without a shell and on Linux replaces the current image in place.
//
// Behavior
//   1. Launch /bin/sh -c true on Linux or cmd.exe /d /c exit 0 on Windows.
//      The shell runs a builtin and starts no further processes.
//   2. Wait for the shell to exit.
//   3. Return zero only if the shell launched and exited successfully.
//
// Remarks
//   os/exec starts the shell directly. Windows ComSpec identifies cmd.exe
//   and /d disables AutoRun commands. anchor_cgo.go preserves the cgo axis.

package main

import (
	"os"
	"os/exec"
	"runtime"
)

func main() {
	var cmd *exec.Cmd
	if runtime.GOOS == "windows" {
		cmd = exec.Command(os.Getenv("ComSpec"), "/d", "/c", "exit", "0")
	} else {
		cmd = exec.Command("/bin/sh", "-c", "true")
	}
	if err := cmd.Run(); err != nil {
		os.Exit(1)
	}
}
