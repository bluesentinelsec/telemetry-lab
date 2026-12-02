// Process Deletion of Its Own Executable (766801b0-43ea-0fe5-ea5c-5a63415dceea)
package main

import (
	"fmt"
	"os"
	"os/exec"
)

func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("retained_marker")
		return
	}
	if len(args) != 3 || (args[0] != "control" && args[0] != "active") {
		os.Exit(2)
	}
	image := `C:\lab\study-probes\DailyMarker.exe`
	if args[0] == "control" {
		image = `C:\lab\study-probes\RetainedMarker.exe`
	}
	child := exec.Command(image)
	child.Stdout, child.Stderr = os.Stdout, os.Stderr
	if err := child.Run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
