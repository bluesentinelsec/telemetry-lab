// Uncommon Process Access Rights For Target Image (0d9cc92d-3ed8-beeb-dea9-8447f14fc31e)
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
