// TTP primitive: file_io
//
//   Write a temporary file and read it back, exercising the file-I/O telemetry
//   family.
//
// Behavior
//   1. Create a file in the system temporary directory.
//   2. Write the 14 bytes "telemetry-lab\n" to it and close it.
//   3. Reopen the file and read the contents back.
//   4. Delete the file.
//
// Remarks
//   The primitive creates its own file, so it takes no arguments and depends
//   on no existing state. Uses os.CreateTemp with the pattern
//   ttp_file_io_*.dat, so the name carries a random component; closes the
//   file, reopens it with os.ReadFile, and deletes it with os.Remove. Go
//   performs file I/O through direct system calls without the C runtime, so
//   anchor_cgo.go imports cgo to make the CGO_ENABLED=1 build link the
//   platform C runtime.

package main

import "os"

func main() {
	f, err := os.CreateTemp("", "ttp_file_io_*.dat")
	if err != nil {
		os.Exit(1)
	}
	name := f.Name()
	if _, err := f.WriteString("telemetry-lab\n"); err != nil {
		os.Exit(1)
	}
	if err := f.Close(); err != nil {
		os.Exit(1)
	}
	content, err := os.ReadFile(name)
	if os.Remove(name) != nil || err != nil || string(content) != "telemetry-lab\n" {
		os.Exit(1)
	}
}
