// TTP composite: privileged_container_launch
//
// Rule under test
//   Name:     Launch Privileged Container
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: The first process starting inside a newly started privileged
//             container.
//
// Behavior
//   1. Connect to the Docker Engine API on /var/run/docker.sock.
//   2. Create a privileged container from image
//      telemetry-lab/deploy-child:fixture with command /bin/sh -c "sleep 1;
//      exec /bin/true" and network mode none.
//   3. Start it, wait for it to exit, then remove it.
//
// Remarks
//   Requires the Docker socket at /var/run/docker.sock and the deploy-child
//   image, prepared by the harness. The detected container start is the
//   launched privileged container, not the composite itself; its entrypoint
//   shell execs /bin/true, and each exec by the container's init process is a
//   container start to the detector.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/docker"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("privileged_container_launch") {
		return
	}
	// Through the Docker Engine API on the mounted Unix socket, deploy a privileged container,
	// wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
	// process after a second, as image entrypoint scripts do; each exec by the container's
	// first process is a container start to the detector.
	docker.Deploy(docker.CreateRequest{
		Image:      "telemetry-lab/deploy-child:fixture",
		Cmd:        []string{"/bin/sh", "-c", "sleep 1; exec /bin/true"},
		HostConfig: docker.HostConfig{NetworkMode: "none", Privileged: true},
	})
	fmt.Print("CASE_OK privileged_container_launch\n")
}
