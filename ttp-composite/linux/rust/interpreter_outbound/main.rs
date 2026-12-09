//! TTP composite: interpreter_outbound
//!
//! Rule under test
//!   Name:     Interpreted procs outbound network activity
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: An outbound network connection by an interpreted-language
//!             process such as python.
//!
//! Behavior
//!   1. Execute /usr/bin/python3 with an inline script that opens a TCP
//!      connection to 198.18.0.1:4447 and exchanges the fixture payload.
//!
//! Remarks
//!   The target is the harness echo fixture at 198.18.0.1:4447.

fn main() {
    if !coverage_suite::begin("interpreter_outbound") {
        return;
    }
    // Start the Python interpreter to connect to the fixture echo service.
    let script = concat!(
        "import socket\n",
        "c=socket.create_connection(('198.18.0.1',4447),timeout=5)\n",
        "c.sendall(b'telemetry-lab-fixture\\n');d=c.recv(64)\n",
        "print('INTERPRETER_OK' if d==b'telemetry-lab-fixture\\n' else 'BAD')\n",
    );
    let (code, out) =
        coverage_suite::spawn_program("/usr/bin/python3", &["python3", "-c", script], None);
    assert_eq!(code, 0);
    assert_eq!(out, b"INTERPRETER_OK\n");
    println!("CASE_OK interpreter_outbound");
}
