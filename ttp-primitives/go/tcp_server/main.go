// TTP primitive: tcp_server
//
//   Accept a TCP connection, receive data, and reply, exercising the server
//   side of the network-connection telemetry family.
//
// Behavior
//   1. Bind a TCP listener to 127.0.0.1 on an ephemeral port (port 0).
//   2. Connect a client socket to that port and accept the connection in the
//      same process.
//   3. Send the 14 bytes "telemetry-lab\n" from the client socket and receive
//      them on the accepted socket.
//   4. Send the same 14 bytes back from the accepted socket as an echo reply.
//   5. Exit 0 if the accepted socket receives all 14 bytes, nonzero otherwise.
//
// Remarks
//   The program plays both client and server on loopback and creates no thread
//   of its own: the connect completes through the kernel listen backlog before
//   accept is called. The client is scaffolding for the server path;
//   tcp_client is the primitive that emphasizes the client path. Uses
//   net.Listen and net.Dial; the client reads the 14-byte echo reply, and a
//   failed echo or reply read exits 1. The net package uses non-blocking
//   sockets driven by the Go runtime network poller (epoll on Linux), not the
//   blocking socket calls used by the C, C++ and Rust implementations.
//   anchor_cgo.go imports cgo so that the CGO_ENABLED=1 build links the
//   platform C runtime.

//go:build linux || windows

package main

import (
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

	req := []byte("telemetry-lab\n")
	if _, err := cli.Write(req); err != nil {
		os.Exit(1)
	}
	buf := make([]byte, len(req))
	if _, err := io.ReadFull(srv, buf); err != nil {
		os.Exit(1)
	}
	// echo reply back to the client
	if _, err := srv.Write(buf); err != nil {
		os.Exit(1)
	}
	reply := make([]byte, len(req))
	if _, err := io.ReadFull(cli, reply); err != nil {
		os.Exit(1)
	}
}
