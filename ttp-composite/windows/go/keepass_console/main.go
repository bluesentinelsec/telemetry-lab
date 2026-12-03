// Remote Thread Created In KeePass.EXE (530de1f5-9a4f-de84-01fd-77d76d53e31e)
package main

import (
	"errors"
	"fmt"
	"os"
	"os/exec"
	"syscall"
	"time"
)

func requestShutdown(active bool, pid int) error {
	deadline := time.Now().Add(6 * time.Second)
	for {
		if _, err := os.Stat("ready"); err == nil {
			break
		} else if !os.IsNotExist(err) {
			return err
		}
		if time.Now().After(deadline) {
			return errors.New("fixture did not become ready")
		}
		time.Sleep(20 * time.Millisecond)
	}
	if !active {
		return os.WriteFile("finish", nil, 0600)
	}
	proc := syscall.NewLazyDLL("kernel32.dll").NewProc("GenerateConsoleCtrlEvent")
	ok, _, err := proc.Call(syscall.CTRL_BREAK_EVENT, uintptr(pid))
	if ok == 0 {
		return err
	}
	return nil
}

func run(active bool) error {
	child := exec.Command(`C:\lab\fixtures\keepass-mock\KeePass.exe`, "--console-shutdown")
	child.SysProcAttr = &syscall.SysProcAttr{CreationFlags: syscall.CREATE_NEW_PROCESS_GROUP}
	if err := child.Start(); err != nil {
		return err
	}
	requestErr := requestShutdown(active, child.Process.Pid)
	exitErr := child.Wait()
	if requestErr != nil {
		return requestErr
	}
	if exitErr != nil {
		return exitErr
	}
	fmt.Println(child.Process.Pid)
	return nil
}

func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("keepass_console")
		return
	}
	if len(args) != 3 || (args[0] != "active" && args[0] != "control") {
		os.Exit(2)
	}
	if err := run(args[0] == "active"); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
