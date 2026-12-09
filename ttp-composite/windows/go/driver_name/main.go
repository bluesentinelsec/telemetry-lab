// TTP composite: driver_name
//
// Rule under test
//   Name:     PUA - System Informer Driver Load
//   Rule ID:  9cc77576-9e50-d2d5-4b29-ecb2adc0764a
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 6 (driver load) where ImageLoaded ends with
//             \SystemInformer.sys or the loaded driver's SHA-256 is one of the
//             listed System Informer hashes.
//
// Behavior
//   1. Connect to the service control manager, open the kernel service
//      TelemetryLabDriver93 and start it, causing Windows to load its driver
//      image.
//
// Remarks
//   The harness stages a copy of the signed inbox Beep driver under the
//   basename SystemInformer.sys and registers the kernel service; the program
//   only starts the already-registered service. Matching is by the
//   \SystemInformer.sys filename, since the Beep hash is not in the rule's
//   list. The service name and image path are not inputs to the measured
//   program.

package main

import (
	"fmt"
	"os"
	"syscall"
	"unsafe"
)

func startFixtureDriver() error {
	api := syscall.NewLazyDLL("advapi32.dll")
	closeHandle := api.NewProc("CloseServiceHandle")
	manager, _, err := api.NewProc("OpenSCManagerW").Call(0, 0, 1) // SC_MANAGER_CONNECT
	if manager == 0 {
		return err
	}
	defer closeHandle.Call(manager)
	name, _ := syscall.UTF16PtrFromString("TelemetryLabDriver93")
	driver, _, err := api.NewProc("OpenServiceW").Call(manager, uintptr(unsafe.Pointer(name)), 0x10) // SERVICE_START
	if driver == 0 {
		return err
	}
	defer closeHandle.Call(driver)
	ok, _, err := api.NewProc("StartServiceW").Call(driver, 0, 0)
	if ok == 0 {
		return err
	}
	return nil
}

func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("driver_name")
		return
	}
	if len(args) != 3 || (args[0] != "active" && args[0] != "control") {
		os.Exit(2)
	}
	if err := startFixtureDriver(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
