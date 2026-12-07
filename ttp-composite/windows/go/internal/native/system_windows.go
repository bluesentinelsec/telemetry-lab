package native

import (
	"encoding/binary"
	"errors"
	"fmt"
	"io"
	"net"
	"os"
	"path/filepath"
	"syscall"
	"time"
	"unsafe"
)

var system32 = filepath.Join(os.Getenv("SystemRoot"), "System32")
var kernel = syscall.NewLazyDLL(filepath.Join(system32, "kernel32.dll"))
var advapi = syscall.NewLazyDLL(filepath.Join(system32, "advapi32.dll"))

func pipeWrite(name *uint16, challenge string) error {
	// Outbound, first instance, byte mode, local clients only.
	handle, _, err := kernel.NewProc("CreateNamedPipeW").Call(uintptr(unsafe.Pointer(name)), 2|0x80000, 8, 1, 256, 256, 1000, 0)
	if syscall.Handle(handle) == syscall.InvalidHandle {
		return err
	}
	defer syscall.CloseHandle(syscall.Handle(handle))
	if err := os.WriteFile("ready", nil, 0600); err != nil {
		return err
	}
	connected, _, err := kernel.NewProc("ConnectNamedPipe").Call(handle, 0)
	if connected == 0 && err != syscall.Errno(535) {
		return err
	}
	units, err := syscall.UTF16FromString(challenge)
	if err != nil {
		return err
	}
	units = units[:len(units)-1]
	data := make([]byte, 2*len(units))
	for i, unit := range units {
		binary.LittleEndian.PutUint16(data[2*i:], unit)
	}
	var sent uint32
	if err := syscall.WriteFile(syscall.Handle(handle), data, &sent, nil); err != nil {
		return err
	}
	if int(sent) != len(data) {
		return errors.New("short write")
	}
	return syscall.FlushFileBuffers(syscall.Handle(handle))
}

func registryWrite(op string, path *uint16, value string) error {
	var key syscall.Handle
	if err := syscall.RegOpenKeyEx(syscall.HKEY_CURRENT_USER, path, 0, syscall.KEY_SET_VALUE, &key); err != nil {
		return err
	}
	defer syscall.RegCloseKey(key)
	name, err := syscall.UTF16PtrFromString(value)
	if err != nil {
		return err
	}
	kind := uintptr(syscall.REG_DWORD)
	data := []byte{1, 0, 0, 0}
	if op == "string" {
		kind = syscall.REG_SZ
		units, err := syscall.UTF16FromString(`C:\Users\Public\TelemetryFixture.txt`)
		if err != nil {
			return err
		}
		data = make([]byte, 2*len(units))
		for i, unit := range units {
			binary.LittleEndian.PutUint16(data[2*i:], unit)
		}
	}
	status, _, _ := advapi.NewProc("RegSetValueExW").Call(uintptr(key), uintptr(unsafe.Pointer(name)), 0, kind, uintptr(unsafe.Pointer(&data[0])), uintptr(len(data)))
	if status != 0 {
		return syscall.Errno(status)
	}
	return nil
}

func systemOperation(op, arg, value string) error {
	name, err := syscall.UTF16PtrFromString(arg)
	if err != nil {
		return err
	}
	switch op {
	case "echo8080":
		ip := net.ParseIP(arg)
		if ip == nil || ip.To4() == nil || len(value) != 24 {
			return errors.New("invalid fixture arguments")
		}
		conn, err := net.DialTimeout("tcp4", net.JoinHostPort(ip.String(), "8080"), 5*time.Second)
		if err != nil {
			return err
		}
		defer conn.Close()
		if err := conn.SetDeadline(time.Now().Add(5 * time.Second)); err != nil {
			return err
		}
		if _, err := io.WriteString(conn, value); err != nil {
			return err
		}
		var reply [24]byte
		if _, err := io.ReadFull(conn, reply[:]); err != nil {
			return err
		}
		fmt.Println(string(reply[:]))
		return nil
	case "calendar":
		file, err := os.OpenFile("calendar-fixture.txt", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if err != nil {
			return err
		}
		created := syscall.NsecToFiletime(1924992000 * 1_000_000_000)
		assignErr := syscall.SetFileTime(syscall.Handle(file.Fd()), &created, nil, nil)
		closeErr := file.Close()
		if assignErr != nil {
			return assignErr
		}
		return closeErr
	case "dns":
		ips, err := net.LookupIP(arg)
		// Sysmon names the process of a DNS query when the event is delivered, up to a few
		// seconds after the query. A program that has already exited is recorded as
		// <unknown process> with a zero ProcessGuid, which cannot be attributed.
		defer time.Sleep(5 * time.Second)
		if err != nil {
			return err
		}
		for _, ip := range ips {
			if ip.To4() != nil {
				fmt.Println(ip.String())
				return nil
			}
		}
		return errors.New("missing IPv4 result")
	case "library", "image_fixture", "component_image":
		pathName := filepath.Join(system32, "vss_ps.dll")
		flags := uintptr(0x800) // LOAD_LIBRARY_SEARCH_SYSTEM32
		if op != "library" {
			basename := "ShellChromeAPI.dll"
			if op == "component_image" {
				basename = "component-image-fixture.dll"
			}
			absolute, err := filepath.Abs(basename)
			if err != nil {
				return err
			}
			pathName = absolute
			flags = 1 // DONT_RESOLVE_DLL_REFERENCES
		}
		name, err := syscall.UTF16PtrFromString(pathName)
		if err != nil {
			return err
		}
		value, _, err := kernel.NewProc("LoadLibraryExW").Call(uintptr(unsafe.Pointer(name)), 0, flags)
		if value == 0 {
			return err
		}
		handle := syscall.Handle(value)
		defer syscall.FreeLibrary(handle)
		var path [260]uint16
		n, _, err := kernel.NewProc("GetModuleFileNameW").Call(uintptr(handle), uintptr(unsafe.Pointer(&path[0])), uintptr(len(path)))
		if n == 0 {
			return err
		}
		if n == uintptr(len(path)) {
			return errors.New("truncated DLL path")
		}
		fmt.Println(syscall.UTF16ToString(path[:n]))
		return nil
	case "pipe":
		return pipeWrite(name, value)
	case "dword", "string":
		return registryWrite(op, name, value)
	}
	return errors.New("unknown native operation")
}
