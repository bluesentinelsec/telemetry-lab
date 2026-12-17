// TTP primitive: tcp_client
//
//   Open a TCP connection and send data, exercising the client side of the
//   network-connection telemetry family.
//
// Behavior
//   1. Bind a TCP listener to 127.0.0.1 on an ephemeral port (port 0).
//   2. Connect a client socket to that port and accept the connection in the
//      same process.
//   3. Send the 14 bytes "telemetry-lab\n" from the client socket.
//   4. Receive the 14 bytes on the accepted socket.
//   5. Exit 0 if all 14 bytes arrive, nonzero otherwise.
//
// Remarks
//   The program plays both client and server on loopback and creates no thread
//   of its own: the connect completes through the kernel listen backlog before
//   accept is called. The listener is scaffolding for the client path;
//   tcp_server is the primitive that emphasizes the server path. Uses
//   net.Listen and net.Dial. The net package uses non-blocking sockets driven
//   by the Go runtime network poller (epoll on Linux), not the blocking socket
//   calls used by the C, C++ and Rust implementations. anchor_cgo.go imports
//   cgo so that the CGO_ENABLED=1 build links the platform C runtime.

//go:build linux || windows

package main

import (
	"bytes"
	"io"
	"net"
	"os"
)

func main() {
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		os.Exit(1)
	}
	defer ln.Close()

	cli, err := net.Dial("tcp", ln.Addr().String())
	if err != nil {
		os.Exit(1)
	}
	defer cli.Close()

	srv, err := ln.Accept()
	if err != nil {
		os.Exit(1)
	}
	defer srv.Close()

	msg := []byte("telemetry-lab\n")
	if _, err := cli.Write(msg); err != nil {
		os.Exit(1)
	}
	buf := make([]byte, len(msg))
	if _, err := io.ReadFull(srv, buf); err != nil || !bytes.Equal(buf, msg) {
		os.Exit(1)
	}
}
