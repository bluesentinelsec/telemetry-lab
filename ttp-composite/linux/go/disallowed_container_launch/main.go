// TTP composite: disallowed_container_launch
//
// Rule under test
//   Name:     Launch Disallowed Container
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A container starting whose image is not in the configured list
//             of allowed containers.
//
// Behavior
//   1. Connect to the Docker Engine API socket at /var/run/docker.sock.
//   2. Create and start a container from image
//      telemetry-lab/unapproved:fixture with network mode none, running
//      /bin/sh -c 'sleep 1; exec /bin/true'.
//   3. Wait for the container to exit and delete it.
//
// Remarks
//   The image is outside the site allow-list in lab-configuration.yaml;
//   requires the Docker Engine socket mounted at /var/run/docker.sock and the
//   fixture image prepared by the harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/docker"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("disallowed_container_launch") {
		return
	}
	// Through the Docker Engine API on the mounted Unix socket, deploy a container from an image repository outside the site allow-list,
	// wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
	// process after a second, as image entrypoint scripts do; each exec by the container's
	// first process is a container start to the detector.
	docker.Deploy(docker.CreateRequest{
		Image:      "telemetry-lab/unapproved:fixture",
		Cmd:        []string{"/bin/sh", "-c", "sleep 1; exec /bin/true"},
		HostConfig: docker.HostConfig{NetworkMode: "none"},
	})
	fmt.Print("CASE_OK disallowed_container_launch\n")
}
