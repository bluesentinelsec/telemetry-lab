// Target rule: Java Process Class File Download
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
