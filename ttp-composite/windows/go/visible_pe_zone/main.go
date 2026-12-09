// TTP composite: visible_pe_zone
//
// Rule under test
//   Name:     Hidden Executable In NTFS Alternate Data Stream
//   Rule ID:  e5cca2eb-74d0-c45b-ec14-3c09f568f8c0
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 15 (alternate data stream created) where the Hash
//             field contains a non-zero IMPHASH, i.e. the file carrying the
//             new stream is a real PE with a computable import hash.
//
// Behavior
//   1. Write the fixed text [ZoneTransfer]\r\nZoneId=3\r\n into the
//      carrier.exe:Zone.Identifier alternate data stream.
//
// Remarks
//   The harness first copies the Windows System32\hostname.exe to carrier.exe
//   so the stream lands on a genuine PE, producing the non-zero IMPHASH the
//   rule needs; the program writes only the Zone.Identifier stream and never
//   alters the executable's primary data.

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
