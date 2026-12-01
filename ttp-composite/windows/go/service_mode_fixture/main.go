// Service Startup Type Change Via Wmic.EXE (22af60d5-e1a2-bc7d-0217-f1b824c64cd4)
package main

import (
	"fmt"
	"os"
	"slices"
)

func main() {
	args := os.Args[1:]
	if slices.Equal(args, []string{"--id"}) {
		fmt.Println("service_mode_fixture")
		return
	}
	if len(args) == 3 && args[0] == "control" {
		return
	}
	if !slices.Equal(args, []string{"service", "where", "Name='TelemetryLabFixture'", "call", "ChangeStartMode", "Manual"}) {
		os.Exit(2)
	}
	if err := os.WriteFile("TelemetryLabFixture.start-mode", []byte("Manual\n"), 0600); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
