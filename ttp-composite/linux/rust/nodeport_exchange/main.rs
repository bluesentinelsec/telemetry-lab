//! TTP composite: nodeport_exchange
//!
//! Rule under test
//!   Name:     Unexpected K8s NodePort Connection
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A network connection by a process inside a container whose
//!             server-side port falls in the Kubernetes NodePort range
//!             30000-32767.
//!
//! Behavior
//!   1. Bind a TCP listener on 198.18.0.1:30080 and connect to it, exchanging
//!      the fixture payload in both directions.
//!
//! Remarks
//!   198.18.0.1:30080 is served by the program's own listener; no Kubernetes
//!   service is involved. The rule keys only on the server port being in the
//!   NodePort range.

use std::net::{TcpListener,TcpStream};
use std::io::{Read,Write};
use std::time::Duration;
fn main(){if !coverage_suite::begin("nodeport_exchange"){return;}
let ln=TcpListener::bind("198.18.0.1:30080").unwrap();
let mut cli=TcpStream::connect_timeout(&ln.local_addr().unwrap(),Duration::from_secs(3)).unwrap();
let (mut srv,_)=ln.accept().unwrap();
for s in [&cli,&srv] {s.set_read_timeout(Some(Duration::from_secs(3))).unwrap();s.set_write_timeout(Some(Duration::from_secs(3))).unwrap();}
cli.write_all(coverage_suite::PAYLOAD).unwrap();let mut b=vec![0;coverage_suite::PAYLOAD.len()];srv.read_exact(&mut b).unwrap();assert_eq!(b,coverage_suite::PAYLOAD);
srv.write_all(&b).unwrap();cli.read_exact(&mut b).unwrap();assert_eq!(b,coverage_suite::PAYLOAD);
println!("CASE_OK nodeport_exchange");}
