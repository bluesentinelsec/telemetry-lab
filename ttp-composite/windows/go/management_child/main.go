// TTP composite: management_child
//
// Rule under test
//   Name:     ManageEngine Endpoint Central Dctask64.EXE Potential Abuse
//   Rule ID:  17d0fe9a-8771-ca6b-faff-84778a0ee63c
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 1 (process creation) where Image ends with
//             \dctask64.exe (or the hash is a listed dctask64 IMPHASH) and the
//             command line contains one of ' executecmd64 ', ' invokeexe ' or
//             ' injectDll '.
//
// Behavior
//   1. Run under a command line containing invokeexe hostname.
//   2. Start System32\hostname.exe and emit the computer name.
//
// Remarks
//   The harness copies the measured program to the name dctask64.exe and
//   supplies the invokeexe hostname arguments; the matching Event 1 is the
//   measured dctask64.exe process's own creation.

package main

import (
	"os"
	"telemetry-lab/windows-composites/internal/native"
)

func main() {
	if len(os.Args) == 4 && os.Args[1] != "control" {
		if os.Args[1] != "active" || os.Args[2] != "invokeexe" || os.Args[3] != "hostname" {
			os.Exit(2)
		}
		os.Args[1] = "active"
	}
	native.Run("management_child", "hostname")
}
