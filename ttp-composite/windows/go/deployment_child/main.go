// TTP composite: deployment_child
//
// Rule under test
//   Name:     Execute Files with Msdeploy.exe
//   Rule ID:  8942a0b9-1353-b295-02ed-3660caeae9fe
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 1 (process creation) where Image ends with
//             \msdeploy.exe and the command line contains all of verb:sync,
//             -source:RunCommand and -dest:runCommand.
//
// Behavior
//   1. Run under the command line -verb:sync -source:RunCommand=hostname
//      -dest:runCommand=local-fixture.
//   2. Start System32\hostname.exe and emit the computer name.
//
// Remarks
//   The harness copies the measured program to the name msdeploy.exe and
//   supplies the three command-line tokens; the matching Event 1 is the
//   measured msdeploy.exe process's own creation. There is no real deployment
//   capability.

package main

import (
	"os"
	"telemetry-lab/windows-composites/internal/native"
)

func main() {
	if len(os.Args) == 4 && os.Args[1] != "control" {
		if os.Args[1] != "-verb:sync" || os.Args[2] != "-source:RunCommand=hostname" || os.Args[3] != "-dest:runCommand=local-fixture" {
			os.Exit(2)
		}
		os.Args[1] = "active"
	}
	native.Run("deployment_child", "hostname")
}
