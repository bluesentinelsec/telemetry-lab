//! TTP composite: interpreter_inbound
//!
//! Rule under test
//!   Name:     Interpreted procs inbound network activity
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: Inbound network activity (listening for or accepting a
//!             connection) by an interpreted-language process such as python.
//!
//! Behavior
//!   1. Execute /usr/bin/python3 with an inline script that binds a TCP socket
//!      to 198.18.0.1:4450 and listens.
//!   2. Connect to that listener from the same process, accept the connection,
//!      and exchange the fixture payload.
//!
//! Remarks
//!   The inbound connection is produced by the program connecting to its own
//!   listener; relies on the harness binding 198.18.0.1 to a local interface.

fn main() {
    if !coverage_suite::begin("interpreter_inbound") {
        return;
    }
    // Start the Python interpreter to listen on and accept a TCP connection.
    let script = concat!(
        "import socket\n",
        "s=socket.socket();s.bind(('198.18.0.1',4450));s.listen(1)\n",
        "c=socket.create_connection(('198.18.0.1',4450),timeout=5);a,_=s.accept()\n",
        "c.sendall(b'telemetry-lab-fixture\\n');d=a.recv(64)\n",
        "print('INTERPRETER_OK' if d==b'telemetry-lab-fixture\\n' else 'BAD')\n",
    );
    let (code, out) =
        coverage_suite::spawn_program("/usr/bin/python3", &["python3", "-c", script], None);
    assert_eq!(code, 0);
    assert_eq!(out, b"INTERPRETER_OK\n");
    println!("CASE_OK interpreter_inbound");
}
