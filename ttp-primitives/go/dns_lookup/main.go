// TTP primitive: dns_lookup
//
//   Resolve a hostname to addresses, exercising the name-resolution telemetry
//   path.
//
// Behavior
//   1. Resolve the hostname localhost to a list of addresses.
//   2. Exit 0 if at least one address is returned, nonzero otherwise.
//
// Remarks
//   The name localhost is resolved on the host itself, so the primitive needs
//   no network access. The resolver is where the runtimes differ most: glibc
//   resolves through NSS modules, musl through its built-in resolver, and a Go
//   binary built without cgo through Go's own resolver. Calls
//   net.DefaultResolver.LookupHost with no service or port. With CGO_ENABLED=1
//   on Linux the net package can use the libc resolver (getaddrinfo); with
//   CGO_ENABLED=0 it always uses Go's built-in resolver. anchor_cgo.go imports
//   cgo so that the CGO_ENABLED=1 build links the platform C runtime.

//go:build linux || windows

package main

import (
	"context"
	"net"
	"os"
)

func main() {
	if !resolveHost("localhost") {
		os.Exit(1)
	}
}

func resolveHost(host string) bool {
	addrs, err := net.DefaultResolver.LookupHost(context.Background(), host)
	return err == nil && len(addrs) > 0
}
