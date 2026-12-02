// Raspberry Robin Initial Execution From External Drive (86be35b0-e5e9-6514-3c8e-c58517919433)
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
