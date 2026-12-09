//! TTP composite: unexpected_inbound
//!
//! Rule under test
//!   Name:     Unexpected inbound connection source
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: An inbound connection whose source IP, network, or domain is not
//!             in the allowed-inbound-source lists.
//!
//! Behavior
//!   1. Bind a listening TCP socket to 198.18.0.1:4447.
//!   2. Connect to it from the same program, accept the connection, and
//!      exchange the payload in both directions.
//!
//! Remarks
//!   Self-contained: the connecting side runs in the same program and its
//!   source address is the lab address 198.18.0.1, which is outside the
//!   allowed-source lists. The rule is disabled upstream and enabled by the
//!   evaluation profile.

use std::net::{TcpListener,TcpStream};
use std::io::{Read,Write};
use std::time::Duration;
fn main(){if !coverage_suite::begin("unexpected_inbound"){return;}
let ln=TcpListener::bind("198.18.0.1:4447").unwrap();
let mut cli=TcpStream::connect_timeout(&ln.local_addr().unwrap(),Duration::from_secs(3)).unwrap();
let (mut srv,_)=ln.accept().unwrap();
for s in [&cli,&srv] {s.set_read_timeout(Some(Duration::from_secs(3))).unwrap();s.set_write_timeout(Some(Duration::from_secs(3))).unwrap();}
cli.write_all(coverage_suite::PAYLOAD).unwrap();let mut b=vec![0;coverage_suite::PAYLOAD.len()];srv.read_exact(&mut b).unwrap();assert_eq!(b,coverage_suite::PAYLOAD);
srv.write_all(&b).unwrap();cli.read_exact(&mut b).unwrap();assert_eq!(b,coverage_suite::PAYLOAD);
println!("CASE_OK unexpected_inbound");}
