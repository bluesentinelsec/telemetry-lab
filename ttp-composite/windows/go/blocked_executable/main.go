// Sysmon Blocked Executable (5dd9120c-635f-ace4-6acf-d10a14229f19)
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
