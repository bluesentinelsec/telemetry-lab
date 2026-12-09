// TTP composite: java_class_download
//
// Rule under test
//   Name:     Java Process Class File Download
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A java process reading from a network socket (recvfrom) a buffer
//             that contains the 0xCAFEBABE Java class-file magic.
//
// Behavior
//   1. Open a TCP connection to 198.18.0.1:4448.
//   2. Receive the four magic bytes 0xCAFEBABE followed by the fixture
//      payload.
//
// Remarks
//   The program runs as a copy named java staged by the harness so the process
//   image name ends in 'java', which the rule requires; the fixture service
//   supplies the class-file magic.

package main

import (
	"bytes"
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"io"
	"net"
)

func main() {
	if !fixture.Begin("java_class_download") {
		return
	}
	// Runs as java (a runtime-staged copy) and receives a class file (0xCAFEBABE magic)
	// from the fixture service with the net package. io.ReadFull reads the connection
	// through the runtime poller, as Go code naturally does; it is kept even where the
	// kernel calls differ from the C reference's recv.
	conn, err := net.Dial("tcp4", "198.18.0.1:4448")
	fixture.Must(err)
	buf := make([]byte, 4+len(fixture.Payload))
	_, err = io.ReadFull(conn, buf)
	fixture.Must(err)
	fixture.Must(conn.Close())
	fixture.Check(bytes.Equal(buf[:4], []byte{0xca, 0xfe, 0xba, 0xbe}), "class file magic")
	fixture.Check(string(buf[4:]) == fixture.Payload, "class file contents")
	fmt.Print("CASE_OK java_class_download\n")
}
