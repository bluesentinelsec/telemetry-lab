//! TTP composite: k8s_api_contact
//!
//! Rule under test
//!   Name:     Contact K8S API Server From Container
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A process inside a container connecting over TCP or UDP to the
//!             Kubernetes API server (the peer resolving to
//!             kubernetes.default.svc.cluster.local), when it is not an allowed
//!             Kubernetes container.
//!
//! Behavior
//!   1. Read KUBERNETES_SERVICE_HOST and KUBERNETES_SERVICE_PORT from the
//!      environment (198.18.0.6 and 443).
//!   2. Open a TCP connection to that address and port and receive the fixture
//!      payload.
//!
//! Remarks
//!   The lab maps 198.18.0.6 to the cluster name
//!   kubernetes.default.svc.cluster.local on the detector host so the rule's
//!   API-server macro matches.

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
