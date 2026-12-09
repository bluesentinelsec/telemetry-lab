// TTP composite: unc_actor
//
// Rule under test
//   Name:     Rundll32 UNC Path Execution
//   Rule ID:  7c2fc809-0fe9-8c6c-f4fe-a91dbe65ad8d
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 1 where the image ends in \rundll32.exe (or
//             OriginalFileName is RUNDLL32.EXE, or the command line contains
//             rundll32) and the command line contains a UNC-style prefix (a
//             space followed by backslashes), excluding \\.\pipe paths.
//
// Behavior
//   1. Start C:\lab\fixtures\command-actors\rundll32.exe with the command-line
//      arguments --escaped-path \\\\localhost\TelemetryLabMarkers\marker.txt
//      (an escaped UNC path).
//   2. The rundll32 fixture decodes the path and reads marker.txt from the
//      \\localhost\TelemetryLabMarkers SMB share.
//
// Remarks
//   rundll32.exe is a lab mock; the harness provisions the loopback SMB share
//   \\localhost\TelemetryLabMarkers with the marker.

package main

import (
	"fmt"
	"os"
	"os/exec"
)

func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("unc_actor")
		return
	}
	if len(args) != 3 || (args[0] != "control" && args[0] != "active") {
		os.Exit(2)
	}
	command := []string{"--escaped-path", "\\\\\\\\localhost\\\\TelemetryLabMarkers\\\\marker.txt"}
	if args[0] == "control" {
		command[1] = "C:\\\\lab\\\\fixtures\\\\command-actors\\\\share\\\\marker.txt"
	}
	child := exec.Command("C:\\lab\\fixtures\\command-actors\\rundll32.exe", command...)
	child.Stdout, child.Stderr = os.Stdout, os.Stderr
	if err := child.Run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
