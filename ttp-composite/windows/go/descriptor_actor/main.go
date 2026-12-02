// Deny Service Access Using Security Descriptor Tampering Via Sc.EXE (6cf82df3-3be9-1771-479c-ba6808f6cc96)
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
