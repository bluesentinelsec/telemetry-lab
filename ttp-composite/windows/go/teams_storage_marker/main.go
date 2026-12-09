// TTP composite: teams_storage_marker
//
// Rule under test
//   Name:     Potentially Suspicious Command Targeting Teams Sensitive Files
//   Rule ID:  667777ac-31ae-30d8-67a9-d89195393282
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 1 where the command line contains
//             \Microsoft\Teams\Local Storage\leveldb (or
//             \Microsoft\Teams\Cookies), excluding the legitimate
//             \Microsoft\Teams\current\Teams.exe image.
//
// Behavior
//   1. Start a child process using the program's own image with the
//      command-line arguments --read-marker "fixture\Microsoft\Teams\Local
//      Storage\leveldb\telemetry-marker.txt".
//   2. The child reads telemetry-marker.txt under that Teams storage path and
//      writes its 32-byte contents to stdout.
//
// Remarks
//   The harness creates the marker file under a test-owned
//   fixture\Microsoft\Teams\Local Storage\leveldb directory in the working
//   directory; only the child process receives the Teams path, and the rule
//   matches that child's command line.

package main

import (
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
)

const marker = `fixture\Microsoft\Teams\Local Storage\leveldb\telemetry-marker.txt`

func run(args []string) error {
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("teams_storage_marker")
		return nil
	}
	if len(args) == 2 && args[0] == "--read-marker" && args[1] == marker {
		file, err := os.Open(marker)
		if err != nil {
			return err
		}
		defer file.Close()
		data, err := io.ReadAll(io.LimitReader(file, 33))
		if err != nil {
			return err
		}
		if len(data) != 32 {
			return errors.New("invalid fixture marker")
		}
		_, err = os.Stdout.Write(data)
		return err
	}
	if len(args) != 3 {
		return errors.New("expected mode and two fixture arguments")
	}
	if args[0] == "control" {
		return nil
	}
	if args[0] != "active" {
		return errors.New("unknown mode")
	}
	image, err := os.Executable()
	if err != nil {
		return err
	}
	child := exec.Command(image, "--read-marker", marker)
	child.Stdout, child.Stderr = os.Stdout, os.Stderr
	return child.Run()
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
