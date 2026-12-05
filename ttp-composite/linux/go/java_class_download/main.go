// Target rule: Java Process Class File Download
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
