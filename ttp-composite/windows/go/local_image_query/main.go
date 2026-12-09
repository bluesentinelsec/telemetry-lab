// TTP composite: local_image_query
//
// Rule under test
//   Name:     Potential Exploitation of RCE Vulnerability CVE-2025-33053 -
//             Process Access
//   Rule ID:  a326b83d-b560-be08-8200-0f2cd7ab7ac7
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 10 (process access) where SourceImage is
//             iediagcmd.exe or CustomShellHost.exe and TargetImage is on a
//             UNC/DavWWWRoot path and ends with one of the listed tools such
//             as \route.exe.
//
// Behavior
//   1. Start C:\lab\fixtures\access120\DavWWWRoot\route.exe with command line
//      route.exe --fixture.
//   2. Open that child with PROCESS_QUERY_LIMITED_INFORMATION and read back
//      its full image path.
//
// Remarks
//   The harness copies the measured program to
//   C:\Windows\System32\CustomShellHost.exe and runs that copy, and also
//   copies it to C:\lab\fixtures\access120\DavWWWRoot\route.exe as the target;
//   both the matching SourceImage name and the DavWWWRoot target path are
//   supplied by the harness. This case is driven by the process-access-120
//   PowerShell harness, not run_native.py.

package main

import (
	"fmt"
	"os"
	"os/exec"
	"strings"
	"syscall"
	"time"
	"unsafe"
)

func query(pid int, expected string) error {
	const processQueryLimitedInformation = 0x1000
	handle, err := syscall.OpenProcess(processQueryLimitedInformation, false, uint32(pid))
	if err != nil {
		return err
	}
	defer syscall.CloseHandle(handle)
	var image [syscall.MAX_PATH]uint16
	length := uint32(len(image))
	proc := syscall.NewLazyDLL("kernel32.dll").NewProc("QueryFullProcessImageNameW")
	ok, _, err := proc.Call(uintptr(handle), 0, uintptr(unsafe.Pointer(&image[0])), uintptr(unsafe.Pointer(&length)))
	if ok == 0 {
		return err
	}
	if !strings.EqualFold(expected, syscall.UTF16ToString(image[:length])) {
		return fmt.Errorf("unexpected child image")
	}
	return nil
}

func run(mode string) error {
	directory := "control"
	if mode == "active" {
		directory = "DavWWWRoot"
	}
	image := `C:\lab\fixtures\access120\` + directory + `\route.exe`
	child := exec.Command(image, "--fixture")
	if err := child.Start(); err != nil {
		return err
	}
	err := query(child.Process.Pid, image)
	if exit := child.Wait(); exit != nil {
		return exit
	}
	if err != nil {
		return err
	}
	fmt.Println(child.Process.Pid)
	return nil
}

func main() {
	if len(os.Args) != 2 {
		os.Exit(2)
	}
	switch os.Args[1] {
	case "--id":
		fmt.Println("local_image_query")
	case "--fixture":
		time.Sleep(2 * time.Second)
	case "active", "control":
		if err := run(os.Args[1]); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	default:
		os.Exit(2)
	}
}
