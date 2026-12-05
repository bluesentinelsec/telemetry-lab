// Target rule: Contact K8S API Server From Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"io"
	"net"
	"os"
)

func main() {
	if !fixture.Begin("k8s_api_contact") {
		return
	}
	// Contact the API server the way in-cluster clients find it: the service address
	// and port from the pod environment. The lab maps the API server's cluster name
	// to an isolated fixture address that serves the payload. io.ReadFull reads the
	// connection through the runtime poller, as Go code naturally does; it is kept
	// even where the kernel calls differ from the C reference's recv.
	host, hostSet := os.LookupEnv("KUBERNETES_SERVICE_HOST")
	port, portSet := os.LookupEnv("KUBERNETES_SERVICE_PORT")
	fixture.Check(hostSet && portSet, "pod service environment")
	conn, err := net.Dial("tcp4", net.JoinHostPort(host, port))
	fixture.Must(err)
	buf := make([]byte, len(fixture.Payload))
	_, err = io.ReadFull(conn, buf)
	fixture.Must(err)
	fixture.Must(conn.Close())
	fixture.Check(string(buf) == fixture.Payload, "payload contents")
	fmt.Print("CASE_OK k8s_api_contact\n")
}
