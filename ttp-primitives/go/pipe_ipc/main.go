// TTP primitive: pipe_ipc
//
//   Pass a message through an anonymous pipe, exercising the pipe, read, and
//   write telemetry family.
//
// Behavior
//   1. Create an anonymous pipe.
//   2. Write the 14 bytes "telemetry-lab\n" to the write end.
//   3. Read 14 bytes back from the read end in the same process.
//   4. Exit 0 if the bytes read equal the bytes written, nonzero otherwise.
//
// Remarks
//   Both ends of the pipe stay in the one process; no child process and no
//   thread is created. Uses os.Pipe. Go creates and uses the pipe through
//   direct system calls without the C runtime, so anchor_cgo.go imports cgo to
//   make the CGO_ENABLED=1 build link the platform C runtime.

//go:build linux || windows

package main

import (
	"bytes"
	"io"
	"os"
)

func main() {
	r, w, err := os.Pipe()
	if err != nil {
		os.Exit(1)
	}
	msg := []byte("telemetry-lab\n")
	if _, err := w.Write(msg); err != nil {
		os.Exit(1)
	}
	buf := make([]byte, len(msg))
	if _, err := io.ReadFull(r, buf); err != nil {
		os.Exit(1)
	}
	r.Close()
	w.Close()
	if !bytes.Equal(buf, msg) {
		os.Exit(1)
	}
}
