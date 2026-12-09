// TTP composite: blocked_executable
//
// Rule under test
//   Name:     Sysmon Blocked Executable
//   Rule ID:  5dd9120c-635f-ace4-6acf-d10a14229f19
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Any Sysmon Event 27 (FileBlockExecutable) on the
//             Microsoft-Windows-Sysmon/Operational channel.
//
// Behavior
//   1. Copy C:\Windows\System32\hostname.exe to a new file named
//      KnownRansomware.exe in the working directory.
//
// Remarks
//   The harness configures Sysmon with a supplemental FileBlockExecutable rule
//   covering the KnownRansomware.exe path, and it is that Sysmon block (not
//   the program) that generates the Event 27 the rule matches; the copied
//   bytes are the benign hostname.exe. The destination name
//   KnownRansomware.exe is hard-coded for the active mode.

package main

import (
	"fmt"
	"io"
	"os"
	"path/filepath"
)

func copyHostname(target string) error {
	source, err := os.Open(filepath.Join(os.Getenv("SystemRoot"), "System32", "hostname.exe"))
	if err != nil {
		return err
	}
	defer source.Close()
	file, err := os.OpenFile(target, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return err
	}
	_, err = io.Copy(file, source)
	closeErr := file.Close()
	if err != nil {
		return err
	}
	return closeErr
}

func main() {
	if len(os.Args) != 2 {
		os.Exit(2)
	}
	var target string
	switch os.Args[1] {
	case "--id":
		fmt.Println("blocked_executable")
		return
	case "active":
		target = "KnownRansomware.exe"
	case "control":
		target = "Allowed.exe"
	default:
		os.Exit(2)
	}
	if err := copyHostname(target); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
