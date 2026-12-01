// ManageEngine Endpoint Central Dctask64.EXE Potential Abuse (17d0fe9a-8771-ca6b-faff-84778a0ee63c)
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
