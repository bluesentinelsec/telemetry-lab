// Target rule: Interpreted procs inbound network activity
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/process"
)

func main() {
	if !fixture.Begin("interpreter_inbound") {
		return
	}
	// Start the Python interpreter to listen on and accept a TCP connection.
	out, status := process.Spawn("/usr/bin/python3", []string{"python3", "-c",
		"import socket\n" +
			"s=socket.socket();s.bind(('198.18.0.1',4450));s.listen(1)\n" +
			"c=socket.create_connection(('198.18.0.1',4450),timeout=5);a,_=s.accept()\n" +
			"c.sendall(b'telemetry-lab-fixture\\n');d=a.recv(64)\n" +
			"print('INTERPRETER_OK' if d==b'telemetry-lab-fixture\\n' else 'BAD')\n"}, -1)
	fixture.Check(status == 0, "interpreter exit status")
	fixture.Check(out == "INTERPRETER_OK\n", "interpreter output")
	fmt.Print("CASE_OK interpreter_inbound\n")
}
