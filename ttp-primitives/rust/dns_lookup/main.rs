//! TTP primitive: dns_lookup
//!
//!   Resolve a hostname to addresses, exercising the name-resolution telemetry
//!   path.
//!
//! Behavior
//!   1. Resolve the hostname localhost to a list of addresses.
//!   2. Exit 0 if at least one address is returned, nonzero otherwise.
//!
//! Remarks
//!   The name localhost is resolved on the host itself, so the primitive needs
//!   no network access. The resolver is where the runtimes differ most: glibc
//!   resolves through NSS modules, musl through its built-in resolver, and a Go
//!   binary built without cgo through Go's own resolver. Calls ("localhost",
//!   80).to_socket_addrs() from std::net, which resolves through getaddrinfo
//!   (libc on Linux, Winsock on Windows).

use std::net::ToSocketAddrs;

fn resolve_host(host: &str) -> bool {
    (host, 80u16).to_socket_addrs().is_ok_and(|addrs| addrs.count() > 0)
}

fn main() {
    std::process::exit(if resolve_host("localhost") { 0 } else { 1 });
}

#[cfg(test)]
#[path = "tests/unit/mod.rs"]
mod tests;
