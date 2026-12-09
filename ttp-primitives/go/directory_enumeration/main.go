// TTP primitive: directory_enumeration
//
//   List the entries of a directory, exercising the directory-read telemetry
//   path.
//
// Behavior
//   1. Open the filesystem root directory (/ on Linux, C:\ on Windows).
//   2. Read every entry in it and count them.
//   3. Exit 0 if at least one entry is read, nonzero otherwise.
//
// Remarks
//   The root directory is always present and is only read, so the primitive is
//   deterministic and needs no setup. Uses os.ReadDir. Go reads the directory
//   through direct system calls without the C runtime, so anchor_cgo.go
//   imports cgo to make the CGO_ENABLED=1 build link the platform C runtime.

//go:build linux || windows

package main

import (
	"os"
	"runtime"
)

func main() {
	root := "/"
	if runtime.GOOS == "windows" {
		root = `C:\`
	}
	entries, err := os.ReadDir(root)
	if err != nil {
		os.Exit(1)
	}
	if len(entries) == 0 {
		os.Exit(1)
	}
}
