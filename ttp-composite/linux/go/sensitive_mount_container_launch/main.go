// TTP composite: sensitive_mount_container_launch
//
// Rule under test
//   Name:     Launch Sensitive Mount Container
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: The first process of a container starts in a container that has
//             a mount from a sensitive host path (such as the Docker socket).
//
// Behavior
//   1. Over the Docker Engine API on the mounted /var/run/docker.sock, create
//      a container from image telemetry-lab/deploy-child:fixture running
//      /bin/sh -c "sleep 1; exec /bin/true" with network mode none and a
//      read-only bind mount of /var/run/docker.sock.
//   2. Start the container, wait for it to exit, and delete it.
//
// Remarks
//   Relies on the Docker socket mounted into the container and the prebuilt
//   telemetry-lab/deploy-child:fixture image staged by the harness.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/docker"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("sensitive_mount_container_launch") {
		return
	}
	// Through the Docker Engine API on the mounted Unix socket, deploy a container with the Docker socket mounted,
	// wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
	// process after a second, as image entrypoint scripts do; each exec by the container's
	// first process is a container start to the detector.
	docker.Deploy(docker.CreateRequest{
		Image:      "telemetry-lab/deploy-child:fixture",
		Cmd:        []string{"/bin/sh", "-c", "sleep 1; exec /bin/true"},
		HostConfig: docker.HostConfig{NetworkMode: "none", Binds: []string{"/var/run/docker.sock:/var/run/docker.sock:ro"}},
	})
	fmt.Print("CASE_OK sensitive_mount_container_launch\n")
}
