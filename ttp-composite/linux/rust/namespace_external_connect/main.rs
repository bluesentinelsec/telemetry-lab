// Target rule: Network Connection outside Local Subnet
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
