// TTP composite: k8s_api_contact
//
// Rule under test
//   Name:     Contact K8S API Server From Container
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A process inside a container connecting over TCP or UDP to the
//             Kubernetes API server (the peer resolving to
//             kubernetes.default.svc.cluster.local), when it is not an allowed
//             Kubernetes container.
//
// Behavior
//   1. Read KUBERNETES_SERVICE_HOST and KUBERNETES_SERVICE_PORT from the
//      environment (198.18.0.6 and 443).
//   2. Open a TCP connection to that address and port and receive the fixture
//      payload.
//
// Remarks
//   The lab maps 198.18.0.6 to the cluster name
//   kubernetes.default.svc.cluster.local on the detector host so the rule's
//   API-server macro matches.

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
