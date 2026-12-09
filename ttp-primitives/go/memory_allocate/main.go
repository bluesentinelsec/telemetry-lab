// TTP primitive: memory_allocate
//
//   Allocate and touch a large heap buffer, exercising the memory-mapping
//   telemetry path.
//
// Behavior
//   1. Allocate one heap buffer of 64 MiB (67,108,864 bytes).
//   2. Write one byte at every 4096-byte offset so that each page of the
//      buffer is faulted in.
//
// Remarks
//   The request is large enough that on Linux the allocator obtains the memory
//   from the kernel with a fresh mmap instead of reusing its free list. Uses
//   make([]byte), served by the Go runtime allocator rather than libc malloc.
//   The buffer is never freed explicitly; it stays referenced
//   (runtime.KeepAlive and a package-level checksum) until the process exits.
//   anchor_cgo.go imports cgo so that the CGO_ENABLED=1 build links the
//   platform C runtime.

//go:build linux || windows

package main

import (
	"runtime"
)

const (
	allocBytes = 64 << 20 // 64 MiB
	page       = 4096
)

// checksum sinks the touched bytes into observable state so the allocation and
// the write loop cannot be optimized away as dead.
var checksum byte

func main() {
	buf := make([]byte, allocBytes)
	for i := 0; i < allocBytes; i += page {
		buf[i] = byte(i)
		checksum += buf[i]
	}
	runtime.KeepAlive(buf)
}
