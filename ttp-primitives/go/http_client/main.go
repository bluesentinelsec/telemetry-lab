// TTP primitive: http_client
//
//   Perform an HTTP GET and an HTTP POST request, exercising the network
//   telemetry family with HTTP framing in the payload.
//
// Behavior
//   1. Bind a TCP listener to 127.0.0.1 on an ephemeral port (port 0).
//   2. Connect a client socket to the listener, accept the connection, and
//      send "GET / HTTP/1.0" with the header "Host: localhost" from the
//      client.
//   3. Read the request on the accepted socket, reply "HTTP/1.0 200 OK" with
//      the 2-byte body "ok", and read the reply on the client.
//   4. Repeat the exchange on a new connection with "POST / HTTP/1.0" carrying
//      the 14-byte body "telemetry-lab\n".
//   5. Exit 0 if both exchanges complete, nonzero otherwise.
//
// Remarks
//   The requests are built by hand over a plain TCP socket; no HTTP or TLS
//   library is used. The program plays both client and server on loopback and
//   creates no thread of its own: the connect completes through the kernel
//   listen backlog before accept is called. Uses net.Listen and net.Dial on a
//   raw TCP connection, deliberately not net/http. The net package uses
//   non-blocking sockets driven by the Go runtime network poller (epoll on
//   Linux), not the blocking socket calls used by the C, C++ and Rust
//   implementations. anchor_cgo.go imports cgo so that the CGO_ENABLED=1 build
//   links the platform C runtime.

//go:build linux || windows

package main

import (
	"io"
	"net"
	"os"
)

// exchange runs one full HTTP round-trip over loopback: client dials and sends
// `request`, the server accepts and reads it and replies, the client reads the
// reply. Both ends stay open throughout the exchange (matching the C ordering in
// ttp-primitives/c/http_client/main.c), so no send races a closed peer.
func exchange(ln net.Listener, request string) bool {
	cli, err := net.Dial("tcp", ln.Addr().String())
	if err != nil {
		return false
	}
	defer cli.Close()

	srv, err := ln.Accept()
	if err != nil {
		return false
	}
	defer srv.Close()

	if _, err := cli.Write([]byte(request)); err != nil {
		return false
	}

	buf := make([]byte, len(request))
	if _, err := io.ReadFull(srv, buf); err != nil || string(buf) != request {
		return false
	}

	resp := "HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\nok"
	if _, err := srv.Write([]byte(resp)); err != nil {
		return false
	}

	reply := make([]byte, len(resp))
	_, err = io.ReadFull(cli, reply)
	return err == nil && string(reply) == resp
}

func main() {
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		os.Exit(1)
	}
	defer ln.Close()

	get := "GET / HTTP/1.0\r\nHost: localhost\r\n\r\n"
	post := "POST / HTTP/1.0\r\nHost: localhost\r\n" +
		"Content-Length: 14\r\n\r\ntelemetry-lab\n"

	if !exchange(ln, get) {
		os.Exit(1)
	}
	if !exchange(ln, post) {
		os.Exit(1)
	}
}
