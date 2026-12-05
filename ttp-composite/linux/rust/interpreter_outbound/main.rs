// Target rule: Interpreted procs outbound network activity
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
