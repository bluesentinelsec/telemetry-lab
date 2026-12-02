package main

import (
	"encoding/binary"
	"errors"
	"fmt"
	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
	"net"
	"os"
	"unicode/utf16"
)

func systemOperation(op, arg, value string) error {
	switch op {
	case "dns":
		ips, err := net.LookupIP(arg)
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
	case "library":
		dll, err := windows.LoadLibraryEx("vss_ps.dll", 0, windows.LOAD_LIBRARY_SEARCH_SYSTEM32)
		if err != nil {
			return err
		}
		defer windows.FreeLibrary(dll)
		path := make([]uint16, 260)
		n, err := windows.GetModuleFileName(dll, &path[0], uint32(len(path)))
		if err != nil {
			return err
		}
		fmt.Println(windows.UTF16ToString(path[:n]))
		return nil
	case "pipe":
		name, err := windows.UTF16PtrFromString(arg)
		if err != nil {
			return err
		}
		p, err := windows.CreateNamedPipe(name, windows.PIPE_ACCESS_OUTBOUND|windows.FILE_FLAG_FIRST_PIPE_INSTANCE, windows.PIPE_REJECT_REMOTE_CLIENTS, 1, 256, 256, 1000, nil)
		if err != nil {
			return err
		}
		defer windows.CloseHandle(p)
		if err := os.WriteFile("ready", nil, 0600); err != nil {
			return err
		}
		if err := windows.ConnectNamedPipe(p, nil); err != nil && err != windows.ERROR_PIPE_CONNECTED {
			return err
		}
		data := utf16.Encode([]rune(value))
		buf := make([]byte, len(data)*2)
		for i, v := range data {
			binary.LittleEndian.PutUint16(buf[i*2:], v)
		}
		var sent uint32
		if err := windows.WriteFile(p, buf, &sent, nil); err != nil {
			return err
		}
		if int(sent) != len(buf) {
			return errors.New("short write")
		}
		return windows.FlushFileBuffers(p)
	case "dword", "string":
		key, err := registry.OpenKey(registry.CURRENT_USER, arg, registry.SET_VALUE)
		if err != nil {
			return err
		}
		defer key.Close()
		if op == "dword" {
			return key.SetDWordValue(value, 1)
		}
		return key.SetStringValue(value, `C:\Users\Public\TelemetryFixture.txt`)
	}
	return errors.New("unknown operation")
}
