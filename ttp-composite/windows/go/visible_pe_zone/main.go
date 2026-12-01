// Hidden Executable In NTFS Alternate Data Stream (e5cca2eb-74d0-c45b-ec14-3c09f568f8c0)
package main

import (
	"fmt"
	"os"
)

func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("visible_pe_zone")
		return
	}
	if len(args) != 3 {
		os.Exit(2)
	}
	if args[0] == "control" {
		return
	}
	if args[0] != "active" {
		os.Exit(2)
	}
	if err := os.WriteFile("carrier.exe:Zone.Identifier", []byte("[ZoneTransfer]\r\nZoneId=3\r\n"), 0600); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
