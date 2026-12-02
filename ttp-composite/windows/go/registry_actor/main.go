// Suspicious Rundll32 Invoking Inline VBScript (dae9779c-fe12-38e4-9c6f-efeca1022e9f)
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
