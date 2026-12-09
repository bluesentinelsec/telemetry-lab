//! TTP composite: java_class_download
//!
//! Rule under test
//!   Name:     Java Process Class File Download
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A java process reading from a network socket (recvfrom) a buffer
//!             that contains the 0xCAFEBABE Java class-file magic.
//!
//! Behavior
//!   1. Open a TCP connection to 198.18.0.1:4448.
//!   2. Receive the four magic bytes 0xCAFEBABE followed by the fixture
//!      payload.
//!
//! Remarks
//!   The program runs as a copy named java staged by the harness so the process
//!   image name ends in 'java', which the rule requires; the fixture service
//!   supplies the class-file magic.

use std::io::Read;
use std::net::{SocketAddr, TcpStream};
fn main() {
    if !coverage_suite::begin("java_class_download") {
        return;
    }
    // Runs as java (a runtime-staged copy) and receives a class file (0xCAFEBABE magic)
    // from the fixture service with std's sockets API, using whatever calls std makes.
    let mut conn = TcpStream::connect(SocketAddr::from(([198, 18, 0, 1], 4448))).unwrap();
    let mut buf = vec![0; 4 + coverage_suite::PAYLOAD.len()];
    conn.read_exact(&mut buf).unwrap();
    drop(conn);
    assert_eq!(buf[..4], [0xca, 0xfe, 0xba, 0xbe]);
    assert_eq!(&buf[4..], coverage_suite::PAYLOAD);
    println!("CASE_OK java_class_download");
}
