// Potentially Suspicious Command Targeting Teams Sensitive Files (667777ac-31ae-30d8-67a9-d89195393282)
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
