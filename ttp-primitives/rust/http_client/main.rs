//! TTP primitive: http_client
//!
//!   Perform an HTTP GET and an HTTP POST request, exercising the network
//!   telemetry family with HTTP framing in the payload.
//!
//! Behavior
//!   1. Bind a TCP listener to 127.0.0.1 on an ephemeral port (port 0).
//!   2. Connect a client socket to the listener, accept the connection, and
//!      send "GET / HTTP/1.0" with the header "Host: localhost" from the
//!      client.
//!   3. Read the request on the accepted socket, reply "HTTP/1.0 200 OK" with
//!      the 2-byte body "ok", and read the reply on the client.
//!   4. Repeat the exchange on a new connection with "POST / HTTP/1.0" carrying
//!      the 14-byte body "telemetry-lab\n".
//!   5. Exit 0 if both exchanges complete, nonzero otherwise.
//!
//! Remarks
//!   The requests are built by hand over a plain TCP socket; no HTTP or TLS
//!   library is used. The program plays both client and server on loopback and
//!   creates no thread of its own: the connect completes through the kernel
//!   listen backlog before accept is called. Uses std::net (TcpListener and
//!   TcpStream), which wraps BSD sockets on Linux and Winsock on Windows.

use std::io::{Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};

/// One full HTTP exchange over loopback: client sends `request`, server reads it
/// and replies, client reads the reply. Both ends stay open throughout, so no
/// send races a closed peer. Returns true on success.
fn exchange(listener: &TcpListener, addr: SocketAddr, request: &[u8]) -> bool {
    let mut client = match TcpStream::connect(addr) {
        Ok(c) => c,
        Err(_) => return false,
    };
    let mut server = match listener.accept() {
        Ok((s, _peer)) => s,
        Err(_) => return false,
    };

    if client.write_all(request).is_err() {
        return false;
    }

    let mut buf = [0u8; 512];
    let incoming = &mut buf[..request.len()];
    if server.read_exact(incoming).is_err() || incoming != request {
        return false; // server reads the request
    }

    let resp = b"HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\nok";
    if server.write_all(resp).is_err() {
        return false;
    }

    let reply = &mut buf[..resp.len()];
    client.read_exact(reply).is_ok() && reply == resp
}

fn main() {
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind loopback listener");
    let addr = listener.local_addr().expect("listener local addr");

    let get = b"GET / HTTP/1.0\r\nHost: localhost\r\n\r\n";
    let post = b"POST / HTTP/1.0\r\nHost: localhost\r\nContent-Length: 14\r\n\r\ntelemetry-lab\n";

    let ok = exchange(&listener, addr, get) && exchange(&listener, addr, post);
    std::process::exit(if ok { 0 } else { 1 });
}
