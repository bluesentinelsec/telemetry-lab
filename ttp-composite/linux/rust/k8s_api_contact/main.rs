// Target rule: Contact K8S API Server From Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
use std::io::Read;
use std::net::TcpStream;
fn main() {
    if !coverage_suite::begin("k8s_api_contact") {
        return;
    }
    // Contact the API server the way in-cluster clients find it: the service address
    // and port from the pod environment. The lab maps the API server's cluster name
    // to an isolated fixture address that serves the payload. std parses an IP
    // literal host without a DNS lookup.
    let host = std::env::var("KUBERNETES_SERVICE_HOST").unwrap();
    let port: u16 = std::env::var("KUBERNETES_SERVICE_PORT")
        .unwrap()
        .parse()
        .unwrap();
    let mut conn = TcpStream::connect((host.as_str(), port)).unwrap();
    let mut buf = vec![0; coverage_suite::PAYLOAD.len()];
    conn.read_exact(&mut buf).unwrap();
    drop(conn);
    assert_eq!(buf, coverage_suite::PAYLOAD);
    println!("CASE_OK k8s_api_contact");
}
