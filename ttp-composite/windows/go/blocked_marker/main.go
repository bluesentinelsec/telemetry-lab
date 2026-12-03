// Sysmon Blocked File Shredding (68f30671-6137-9dd2-97aa-cc8958cbd7cc)
package main

import (
	"fmt"
	"os"
	"os/exec"
)

func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("blocked_marker")
		return
	}
	if len(args) != 3 || (args[0] != "control" && args[0] != "active") {
		os.Exit(2)
	}
	argument := `C:\lab\blocking-probe\marker.txt`
	if args[0] == "control" {
		argument = "-?"
	}
	child := exec.Command(`C:\lab\blocking-probe\sdelete64.exe`, "-accepteula", "-nobanner", argument)
	child.Stdout, child.Stderr = os.Stdout, os.Stderr
	err := child.Run()
	if child.ProcessState == nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	fmt.Printf("\nvendor_exit=%d\n", child.ProcessState.ExitCode())
}
