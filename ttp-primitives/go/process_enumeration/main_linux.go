// TTP primitive: process_enumeration
//
//   Enumerate the running processes, exercising the process-table read path.
//
// Behavior
//   1. On Linux, open /proc, read its entries, and count the numeric
//      process-ID entries.
//   2. On Windows, take a Toolhelp process snapshot (CreateToolhelp32Snapshot
//      with TH32CS_SNAPPROCESS) and count the entries returned by walking it
//      with Process32First and Process32Next.
//   3. Exit 0 if at least one process is counted, nonzero otherwise.
//
// Remarks
//   The primitive is read-only and opens no individual process. The entry
//   point is split by build tag into main_linux.go (os.ReadDir, all-digit
//   names) and main_windows.go (the Toolhelp wrappers in the syscall package).
//   Go reads the process table through direct system calls without the C
//   runtime, so anchor_cgo.go imports cgo to make the CGO_ENABLED=1 build link
//   the platform C runtime.

//go:build linux

package main

import (
	"os"
)

func countProcesses() int {
	entries, err := os.ReadDir("/proc")
	if err != nil {
		return -1
	}
	pids := 0
	for _, e := range entries {
		if allDigits(e.Name()) {
			pids++
		}
	}
	return pids
}

func main() {
	if countProcesses() <= 0 {
		os.Exit(1)
	}
}

func allDigits(s string) bool {
	if s == "" {
		return false
	}
	for _, r := range s {
		if r < '0' || r > '9' {
			return false
		}
	}
	return true
}
