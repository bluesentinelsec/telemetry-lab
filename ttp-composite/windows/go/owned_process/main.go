// TTP composite: owned_process
//
// Rule under test
//   Name:     Uncommon Process Access Rights For Target Image
//   Rule ID:  0d9cc92d-3ed8-beeb-dea9-8447f14fc31e
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 10 (process access) where TargetImage ends in
//             \calc.exe, \calculator.exe, \mspaint.exe, \notepad.exe,
//             \ping.exe, \wordpad.exe or \write.exe and GrantedAccess is
//             0x1FFFFF (PROCESS_ALL_ACCESS).
//
// Behavior
//   1. Start C:\lab\fixtures\command-actors\calc.exe.
//   2. Open a handle to that child with PROCESS_ALL_ACCESS (0x1FFFFF) and read
//      its PID back through the handle.
//   3. Wait for the child to exit.
//
// Remarks
//   calc.exe here is a lab-provisioned fixture, not the Windows calculator.

package main

import (
	"fmt"
	"os"
	"os/exec"
	"syscall"
)

func run(active bool) error {
	image := `C:\lab\fixtures\command-actors\calc.exe`
	if !active {
		image = `C:\lab\fixtures\command-actors\TelemetryCalculator.exe`
	}
	child := exec.Command(image)
	if err := child.Start(); err != nil {
		return err
	}
	const access = 0x1fffff
	handle, err := syscall.OpenProcess(access, false, uint32(child.Process.Pid))
	observed := uintptr(0)
	if err == nil {
		observed, _, _ = syscall.NewLazyDLL("kernel32.dll").NewProc("GetProcessId").Call(uintptr(handle))
		syscall.CloseHandle(handle)
	}
	if exit := child.Wait(); exit != nil {
		return exit
	}
	if err != nil {
		return err
	}
	if int(observed) != child.Process.Pid {
		return fmt.Errorf("child identity mismatch")
	}
	fmt.Println(observed)
	return nil
}
func main() {
	a := os.Args[1:]
	if len(a) == 1 && a[0] == "--id" {
		fmt.Println("owned_process")
		return
	}
	if len(a) != 3 || (a[0] != "active" && a[0] != "control") {
		os.Exit(2)
	}
	if err := run(a[0] == "active"); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
