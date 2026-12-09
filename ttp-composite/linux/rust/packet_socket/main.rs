//! TTP composite: packet_socket
//!
//! Rule under test
//!   Name:     Packet socket created in container
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: Creation of an AF_PACKET socket by a process inside a container.
//!
//! Behavior
//!   1. Create an AF_PACKET SOCK_RAW socket with protocol ETH_P_ALL, then close
//!      it.
//!
//! Remarks
//!   Requires CAP_NET_RAW, granted by the harness; the socket is closed
//!   immediately and captures no traffic.

fn main() {
    if !coverage_suite::begin("packet_socket") {
        return;
    }
    coverage_suite::packet_socket();
    println!("CASE_OK packet_socket");
}
