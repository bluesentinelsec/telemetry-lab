package native

import (
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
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
	case "hostname":
		cmd := exec.Command(filepath.Join(system32, "hostname.exe"))
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "version":
		cmd := exec.Command(filepath.Join(system32, "cmd.exe"), "/d", "/c", "ver")
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "support_read":
		cmd := exec.Command(filepath.Join(system32, "cmd.exe"), "/d", "/c", "type", ".\\Temp\\ScreenConnect\\marker.txt")
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "marker_read":
		cmd := exec.Command(filepath.Join(system32, "cmd.exe"), "/d", "/c", "type", "gthread-3.6.dll")
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "attribute":
		cmd := exec.Command(filepath.Join(system32, "attrib.exe"), "+s", ".\\Downloads\\fixture.bat")
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "service_marker":
		if !strings.HasPrefix(args[1], "HKCU\\Software\\TelemetryLab-") {
			return fmt.Errorf("invalid fixture key")
		}
		cmd := exec.Command(filepath.Join(system32, "reg.exe"), "add", args[1], "/v", "ImagePath", "/t", "REG_SZ", "/d", "TelemetryFixture", "/f")
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "classes_marker":
		token := args[1]
		if len(token) != 32 || strings.Trim(token, "0123456789abcdef") != "" {
			return fmt.Errorf("invalid registry fixture identifier")
		}
		key := `HKCR\ms-msdt\TelemetryLab-` + token
		cmd := exec.Command(filepath.Join(system32, "reg.exe"), "add", key, "/v", "TelemetryMarker", "/t", "REG_SZ", "/d", "TelemetryFixture", "/f")
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
	case "help_marker":
		if !strings.HasPrefix(args[1], "HKLM\\SOFTWARE\\Microsoft\\HTMLHelp\\data-TelemetryLab-") {
			return fmt.Errorf("invalid fixture key")
		}
		cmd := exec.Command(filepath.Join(system32, "reg.exe"), "add", args[1], "/v", "TelemetryMarker", "/t", "REG_SZ", "/d", "TelemetryFixture", "/f")
		cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
		return cmd.Run()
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
