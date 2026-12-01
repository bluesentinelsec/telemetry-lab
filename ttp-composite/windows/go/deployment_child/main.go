// Execute Files with Msdeploy.exe (8942a0b9-1353-b295-02ed-3660caeae9fe)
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
