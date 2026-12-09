// TTP composite: retained_marker
//
// Rule under test
//   Name:     Process Deletion of Its Own Executable
//   Rule ID:  766801b0-43ea-0fe5-ea5c-5a63415dceea
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 23 or 26 (file delete) where the deleted
//             TargetFilename equals the deleting process's own Image path.
//
// Behavior
//   1. Start the fixture C:\lab\study-probes\DailyMarker.exe.
//   2. The DailyMarker.exe fixture deletes its own executable file, releasing
//      one of the two hard links to its backing image.
//
// Remarks
//   The harness stages DailyMarker.exe and RetainedMarker.exe as two hard
//   links to one backing image; the marker-maintenance fixture, not the
//   composite, performs the self-deletion, and the harness confirms the
//   backing image and its SHA-256 survive.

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
