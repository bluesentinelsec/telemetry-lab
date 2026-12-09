//! TTP primitive: tcp_server
//!
//!   Accept a TCP connection, receive data, and reply, exercising the server
//!   side of the network-connection telemetry family.
//!
//! Behavior
//!   1. Bind a TCP listener to 127.0.0.1 on an ephemeral port (port 0).
//!   2. Connect a client socket to that port and accept the connection in the
//!      same process.
//!   3. Send the 14 bytes "telemetry-lab\n" from the client socket and receive
//!      them on the accepted socket.
//!   4. Send the same 14 bytes back from the accepted socket as an echo reply.
//!   5. Exit 0 if the accepted socket receives all 14 bytes, nonzero otherwise.
//!
//! Remarks
//!   The program plays both client and server on loopback and creates no thread
//!   of its own: the connect completes through the kernel listen backlog before
//!   accept is called. The client is scaffolding for the server path;
//!   tcp_client is the primitive that emphasizes the client path. Uses std::net
//!   (TcpListener and TcpStream), which wraps BSD sockets on Linux and Winsock
//!   on Windows. The client reads the 14-byte echo reply and the exit status
//!   depends on it matching the request.

use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};

fn main() {
    let req = b"telemetry-lab\n";
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind loopback listener");
    let addr = listener.local_addr().expect("listener local addr");

    let mut client = TcpStream::connect(addr).expect("connect to loopback");
    let (mut server, _peer) = listener.accept().expect("accept connection");

    client.write_all(req).expect("client send");

    let mut buf = vec![0u8; req.len()];
    server.read_exact(&mut buf).expect("server recv");
    server.write_all(&buf).expect("server echo reply"); // echo reply

    let mut reply = vec![0u8; req.len()];
    client.read_exact(&mut reply).expect("client recv reply");
    std::process::exit(if reply == req { 0 } else { 1 });
}
