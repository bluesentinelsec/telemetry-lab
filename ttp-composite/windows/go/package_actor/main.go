// TTP composite: package_actor
//
// Rule under test
//   Name:     Raspberry Robin Initial Execution From External Drive
//   Rule ID:  86be35b0-e5e9-6514-3c8e-c58517919433
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 1 where the parent image ends in \cmd.exe with a
//             command line containing /r and ending in .usb (or
//             .bin/.ico/.lnk/.lo/.sv), the child image ends in \msiexec.exe
//             with a /q switch, and the command line contains http: or https:.
//
// Behavior
//   1. Start C:\lab\fixtures\command-actors\cmd.exe with the command line
//      arguments /r package.usb.
//   2. The cmd.exe fixture reads the manifest and launches the msiexec.exe
//      fixture with a /q switch and an http(s) URL that resolves to a local
//      marker file.
//
// Remarks
//   cmd.exe and msiexec.exe are lab mocks under
//   C:\lab\fixtures\command-actors, not the real system binaries; together
//   they produce the parent/child chain and URL the rule matches.

package main

import (
	"fmt"
	"os"
	"os/exec"
)

func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("package_actor")
		return
	}
	if len(args) != 3 || (args[0] != "control" && args[0] != "active") {
		os.Exit(2)
	}
	command := []string{"/r", "package.usb"}
	if args[0] == "control" {
		command[1] = "package.txt"
	}
	child := exec.Command("C:\\lab\\fixtures\\command-actors\\cmd.exe", command...)
	child.Stdout, child.Stderr = os.Stdout, os.Stderr
	if err := child.Run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
