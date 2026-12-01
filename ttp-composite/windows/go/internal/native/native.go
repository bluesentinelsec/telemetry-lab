package native

import (
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
)

func perform(op string, args []string) error {
	if len(args) != 3 {
		return fmt.Errorf("expected mode, source, destination")
	}
	if args[0] == "control" {
		return nil
	}
	if args[0] != "active" {
		return fmt.Errorf("unknown mode")
	}
	switch op {
	case "defaultpack":
		cmd := exec.Command(`C:\lab\fixtures\defaultpack-mock\DefaultPack.exe`)
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "office_echo":
		cmd := exec.Command(`C:\lab\fixtures\excel-mock\Excel.exe`, args[2])
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "mof", "identity":
		var cmd *exec.Cmd
		if op == "mof" {
			cmd = exec.Command(filepath.Join(system32, "wbem", "mofcomp.exe"), "-check", args[1])
		} else {
			cmd = exec.Command(filepath.Join(system32, "cmd.exe"), "/C", "whoami")
		}
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "delete":
		return os.Remove(args[2])
	case "copy":
		input, err := os.Open(args[1])
		if err != nil {
			return err
		}
		defer input.Close()
		output, err := os.OpenFile(args[2], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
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
		return systemOperation(op, args[1], args[2])
	}
}

func Run(caseID, operation string) {
	if len(os.Args) == 2 && os.Args[1] == "--id" {
		fmt.Println(caseID)
		return
	}
	if err := perform(operation, os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
