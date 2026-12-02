package main

import (
	"fmt"
	"io"
	"os"
)

func perform(args []string) error {
	if len(args) != 4 {
		return fmt.Errorf("expected mode, operation, source, destination")
	}
	if args[0] == "control" {
		return nil
	}
	if args[0] != "active" {
		return fmt.Errorf("unknown mode")
	}
	switch args[1] {
	case "delete":
		return os.Remove(args[3])
	case "copy":
		input, err := os.Open(args[2])
		if err != nil {
			return err
		}
		defer input.Close()
		output, err := os.OpenFile(args[3], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
		if err != nil {
			return err
		}
		_, err = io.Copy(output, input)
		closeErr := output.Close()
		if err != nil {
			return err
		}
		return closeErr
	default:
		return systemOperation(args[1], args[2], args[3])
	}
}

func main() {
	if err := perform(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
