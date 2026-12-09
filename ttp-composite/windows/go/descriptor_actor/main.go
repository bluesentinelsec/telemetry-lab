// TTP composite: descriptor_actor
//
// Rule under test
//   Name:     Deny Service Access Using Security Descriptor Tampering Via
//             Sc.EXE
//   Rule ID:  6cf82df3-3be9-1771-479c-ba6808f6cc96
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 1 (process creation) for an image ending in \sc.exe
//             (or OriginalFileName sc.exe) whose command line contains sdset
//             together with a deny ACE (D;) and an interactive-user trustee
//             (;IU).
//
// Behavior
//   1. Launch C:\lab\fixtures\command-actors\sc.exe with arguments: sdset
//      TelemetryMock D:(D;;RP;;;IU).
//
// Remarks
//   sc.exe is a lab mock that serializes the DACL into a private
//   mock-service.sd file rather than touching a real service; the deny ACE
//   string D:(D;;RP;;;IU) is what satisfies the rule.

package main

import (
	"fmt"
	"os"
	"os/exec"
)

func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("descriptor_actor")
		return
	}
	if len(args) != 3 || (args[0] != "control" && args[0] != "active") {
		os.Exit(2)
	}
	command := []string{"sdset", "TelemetryMock", "D:(D;;RP;;;IU)"}
	if args[0] == "control" {
		command[2] = "D:(A;;RP;;;IU)"
	}
	child := exec.Command("C:\\lab\\fixtures\\command-actors\\sc.exe", command...)
	child.Stdout, child.Stderr = os.Stdout, os.Stderr
	if err := child.Run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
