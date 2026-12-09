//! TTP composite: miner_port_exchange
//!
//! Rule under test
//!   Name:     Detect outbound connections to common miner pool ports
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: An outbound connection (connect/sendto/sendmsg) to a destination
//!             that is neither loopback nor an RFC 1918 address, on one of the
//!             known cryptomining pool ports (here 3333).
//!
//! Behavior
//!   1. Bind a TCP listener on 198.18.0.1:3333 and connect to it, exchanging
//!      the fixture payload in both directions.
//!
//! Remarks
//!   198.18.0.1 is a benchmarking address (non-loopback, non-RFC1918) served by
//!   the program's own listener; no real miner pool is contacted.

use std::net::{TcpListener,TcpStream};
use std::io::{Read,Write};
use std::time::Duration;
fn main(){if !coverage_suite::begin("miner_port_exchange"){return;}
let ln=TcpListener::bind("198.18.0.1:3333").unwrap();
let mut cli=TcpStream::connect_timeout(&ln.local_addr().unwrap(),Duration::from_secs(3)).unwrap();
let (mut srv,_)=ln.accept().unwrap();
for s in [&cli,&srv] {s.set_read_timeout(Some(Duration::from_secs(3))).unwrap();s.set_write_timeout(Some(Duration::from_secs(3))).unwrap();}
cli.write_all(coverage_suite::PAYLOAD).unwrap();let mut b=vec![0;coverage_suite::PAYLOAD.len()];srv.read_exact(&mut b).unwrap();assert_eq!(b,coverage_suite::PAYLOAD);
srv.write_all(&b).unwrap();cli.read_exact(&mut b).unwrap();assert_eq!(b,coverage_suite::PAYLOAD);
println!("CASE_OK miner_port_exchange");}
