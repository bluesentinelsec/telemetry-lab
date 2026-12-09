//! TTP primitive: tcp_client
//!
//!   Open a TCP connection and send data, exercising the client side of the
//!   network-connection telemetry family.
//!
//! Behavior
//!   1. Bind a TCP listener to 127.0.0.1 on an ephemeral port (port 0).
//!   2. Connect a client socket to that port and accept the connection in the
//!      same process.
//!   3. Send the 14 bytes "telemetry-lab\n" from the client socket.
//!   4. Receive the 14 bytes on the accepted socket.
//!   5. Exit 0 if all 14 bytes arrive, nonzero otherwise.
//!
//! Remarks
//!   The program plays both client and server on loopback and creates no thread
//!   of its own: the connect completes through the kernel listen backlog before
//!   accept is called. The listener is scaffolding for the client path;
//!   tcp_server is the primitive that emphasizes the server path. Uses std::net
//!   (TcpListener and TcpStream), which wraps BSD sockets on Linux and Winsock
//!   on Windows.

use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};

fn main() {
    let msg = b"telemetry-lab\n";
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind loopback listener");
    let addr = listener.local_addr().expect("listener local addr");

    let mut client = TcpStream::connect(addr).expect("connect to loopback");
    let (mut server, _peer) = listener.accept().expect("accept connection");

    client.write_all(msg).expect("client send");

    let mut buf = vec![0u8; msg.len()];
    server.read_exact(&mut buf).expect("server recv");
    std::process::exit(if buf == msg { 0 } else { 1 });
}
