// TTP composite: debugger_attach
//
// Rule under test
//   Name:     Remote Thread Creation In Uncommon Target Image
//   Rule ID:  43e75355-271c-2069-4eca-cc2e117f8510
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 8 (create remote thread) where TargetImage ends
//             with \spoolsv.exe (among other listed images) and the source
//             image is not one of the filtered legitimate processes.
//
// Behavior
//   1. Start C:\lab\fixtures\print-worker-mock\spoolsv.exe with command line
//      spoolsv.exe --worker-session and wait for it to drop a ready marker.
//   2. Attach to the worker as a debugger with DebugActiveProcess and continue
//      debug events until the worker's initial breakpoint exception is
//      observed, then detach.
//   3. Write a finish marker and wait for the worker to exit.
//
// Remarks
//   The remote thread into spoolsv.exe is the break-in thread Windows injects
//   when a debugger attaches, not a thread the program creates explicitly. The
//   mock print worker is a lab fixture at a fixed path.

package main

import (
	"errors"
	"fmt"
	"os"
	"os/exec"
	"runtime"
	"syscall"
	"time"
	"unsafe"
)

// The Windows AMD64 DEBUG_EVENT union is 160 bytes, aligned to eight.
// For image events the first union member is a file handle.
type debugEvent struct {
	kind, process, thread uint32
	data                  [20]uint64
}
type exceptionInfo struct {
	code, flags     uint32
	record, address uintptr
	count           uint32
	parameters      [15]uintptr
	firstChance     uint32
}

func observe(child *os.Process) error {
	runtime.LockOSThread()
	defer runtime.UnlockOSThread()
	kernel := syscall.NewLazyDLL("kernel32.dll")
	wait := kernel.NewProc("WaitForDebugEvent")
	resume := kernel.NewProc("ContinueDebugEvent")
	pid := uintptr(child.Pid)
	if ok, _, err := kernel.NewProc("DebugActiveProcess").Call(pid); ok == 0 {
		return err
	}
	var observed bool
	var eventErr error
	deadline := time.Now().Add(5 * time.Second)
	for !observed && time.Now().Before(deadline) {
		var event debugEvent
		ok, _, err := wait.Call(uintptr(unsafe.Pointer(&event)), 250)
		if ok == 0 {
			if err == syscall.Errno(121) {
				continue
			} // ERROR_SEM_TIMEOUT
			eventErr = err
			break
		}
		disposition := uintptr(0x00010002) // DBG_CONTINUE
		switch event.kind {
		case 3, 6: // CREATE_PROCESS_DEBUG_EVENT, LOAD_DLL_DEBUG_EVENT
			if handle := syscall.Handle(event.data[0]); handle != 0 {
				syscall.CloseHandle(handle)
			}
		case 1: // EXCEPTION_DEBUG_EVENT
			info := (*exceptionInfo)(unsafe.Pointer(&event.data))
			observed = uintptr(event.process) == pid && info.firstChance != 0 && info.code == 0x80000003
			if !observed {
				disposition = 0x80010001
			} // DBG_EXCEPTION_NOT_HANDLED
		}
		if ok, _, err := resume.Call(uintptr(event.process), uintptr(event.thread), disposition); ok == 0 {
			eventErr = err
			break
		}
	}
	if ok, _, err := kernel.NewProc("DebugActiveProcessStop").Call(pid); ok == 0 {
		return err
	}
	if eventErr != nil {
		return eventErr
	}
	if !observed {
		return errors.New("initial breakpoint timed out")
	}
	return nil
}

func session(child *os.Process, active bool) error {
	deadline := time.Now().Add(5 * time.Second)
	for {
		if _, err := os.Stat("ready"); err == nil {
			break
		} else if !os.IsNotExist(err) {
			return err
		}
		if time.Now().After(deadline) {
			return errors.New("worker readiness timed out")
		}
		time.Sleep(20 * time.Millisecond)
	}
	if active {
		return observe(child)
	}
	return nil
}

func run(active bool) error {
	child := exec.Command(`C:\lab\fixtures\print-worker-mock\spoolsv.exe`, "--worker-session")
	if err := child.Start(); err != nil {
		return err
	}
	observation := session(child.Process, active)
	finish := os.WriteFile("finish", nil, 0600)
	exit := child.Wait()
	if err := errors.Join(observation, finish, exit); err != nil {
		return err
	}
	result := "control"
	if active {
		result = "breakpoint"
	}
	fmt.Println(child.Process.Pid, result)
	return nil
}
func main() {
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--id" {
		fmt.Println("debugger_attach")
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
