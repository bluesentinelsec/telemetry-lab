//! TTP composite: namespace_external_connect
//!
//! Rule under test
//!   Name:     Network Connection outside Local Subnet
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A network connection by a container whose pod namespace is
//!             listed as restricted to the local subnet, to a peer outside that
//!             subnet.
//!
//! Behavior
//!   1. Connect to 198.18.0.1:4445 and read the fixture payload.
//!
//! Remarks
//!   Depends on the harness: the container must be labelled with the
//!   telemetry-lab pod namespace (restricted to the local subnet by lab
//!   configuration) and a fixture peer must serve the payload at
//!   198.18.0.1:4445.

use std::io::Read;
use std::net::TcpStream;
fn main() {
    if !coverage_suite::begin("namespace_external_connect") {
        return;
    }
    // From a pod in a namespace restricted to the local subnet, connect to an address
    // outside RFC 1918 space (an isolated fixture peer) and receive the payload.
    let mut conn = TcpStream::connect(("198.18.0.1", 4445)).unwrap();
    let mut buf = vec![0; coverage_suite::PAYLOAD.len()];
    conn.read_exact(&mut buf).unwrap();
    drop(conn);
    assert_eq!(buf, coverage_suite::PAYLOAD);
    println!("CASE_OK namespace_external_connect");
}
