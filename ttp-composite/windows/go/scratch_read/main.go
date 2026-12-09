// TTP composite: scratch_read
//
// Rule under test
//   Name:     Potential Defense Evasion Via Raw Disk Access By Uncommon Tools
//   Rule ID:  f4ca1a32-116e-1b6b-6d74-233983928c00
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 9 (raw access read) where the reading process image
//             is not on the allow-list of system, Defender and update paths
//             and the device is not a floppy.
//
// Behavior
//   1. Open the raw device \\.\TelemetryLabReadProbe for read.
//   2. Read one 4096-byte sector and compare it to a reference page.
//
// Remarks
//   The harness mounts a lab-owned read-only 8 MiB VHD exposed as
//   \\.\TelemetryLabReadProbe and provides the reference page at C:\Program
//   Files\TelemetryLabReadProbe\reference.bin.

package main

import (
	"bytes"
	"fmt"
	"os"
	"syscall"
	"unsafe"
)

const reference = `C:\Program Files\TelemetryLabReadProbe\reference.bin`

func compare(active bool) error {
	expected, err := os.ReadFile(reference)
	if err != nil {
		return err
	}
	if len(expected) != 4096 {
		return fmt.Errorf("invalid reference size")
	}
	path := reference
	if active {
		path = `\\.\TelemetryLabReadProbe`
	}
	name, err := syscall.UTF16PtrFromString(path)
	if err != nil {
		return err
	}
	h, err := syscall.CreateFile(name, syscall.GENERIC_READ, syscall.FILE_SHARE_READ|syscall.FILE_SHARE_WRITE, nil, syscall.OPEN_EXISTING, syscall.FILE_ATTRIBUTE_NORMAL, 0)
	if err != nil {
		return err
	}
	defer syscall.CloseHandle(h)
	var buffer [8192]byte
	offset := (-uintptr(unsafe.Pointer(&buffer[0]))) & 4095
	aligned := buffer[offset : offset+4096]
	var n uint32
	if err = syscall.ReadFile(h, aligned, &n, nil); err != nil {
		return err
	}
	if n != 4096 || !bytes.Equal(aligned, expected) {
		return fmt.Errorf("sector differs from reference")
	}
	fmt.Println("matched")
	return nil
}
func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("scratch_read")
		return
	}
	if len(args) != 3 || (args[0] != "active" && args[0] != "control") {
		os.Exit(2)
	}
	if err := compare(args[0] == "active"); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
