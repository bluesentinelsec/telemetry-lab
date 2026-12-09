// TTP composite: registry_actor
//
// Rule under test
//   Name:     Suspicious Rundll32 Invoking Inline VBScript
//   Rule ID:  dae9779c-fe12-38e4-9c6f-efeca1022e9f
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 1 where the command line contains all of
//             rundll32.exe, Execute, RegRead and window.close.
//
// Behavior
//   1. Start C:\lab\fixtures\command-actors\rundll32.exe with the command-line
//      arguments Execute RegRead window.close.
//   2. The rundll32 fixture reads a provisioned registry marker value and
//      prints it.
//
// Remarks
//   rundll32.exe is a lab mock, not the real rundll32; the harness provisions
//   HKLM\SOFTWARE\TelemetryLab\CommandActor\Marker for it to read.

package main

import (
	"fmt"
	"os"
	"os/exec"
)

func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("registry_actor")
		return
	}
	if len(args) != 3 || (args[0] != "control" && args[0] != "active") {
		os.Exit(2)
	}
	command := []string{"Execute", "RegRead", "window.close"}
	if args[0] == "control" {
		command[1] = "ReadValue"
	}
	child := exec.Command("C:\\lab\\fixtures\\command-actors\\rundll32.exe", command...)
	child.Stdout, child.Stderr = os.Stdout, os.Stderr
	if err := child.Run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
