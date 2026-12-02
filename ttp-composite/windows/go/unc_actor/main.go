// Rundll32 UNC Path Execution (7c2fc809-0fe9-8c6c-f4fe-a91dbe65ad8d)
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
