// TTP composite: root_container_launch
//
// Rule under test
//   Name:     Container Run as Root User
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: The first process (vpid 1) of a container runs as the root user
//             (uid 0).
//
// Behavior
//   1. Over the Docker Engine API on the mounted /var/run/docker.sock, create
//      a container from image telemetry-lab/deploy-child:fixture running
//      /bin/sh -c "sleep 1; exec /bin/true" as user root with network mode
//      none.
//   2. Start the container, wait for it to exit, and delete it.
//
// Remarks
//   Relies on the Docker socket mounted into the container and the prebuilt
//   telemetry-lab/deploy-child:fixture image staged by the harness. The rule
//   is disabled upstream and enabled by the evaluation profile.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/docker"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("root_container_launch") {
		return
	}
	// Through the Docker Engine API on the mounted Unix socket, deploy a container whose main process runs as root,
	// wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
	// process after a second, as image entrypoint scripts do; each exec by the container's
	// first process is a container start to the detector.
	docker.Deploy(docker.CreateRequest{
		Image:      "telemetry-lab/deploy-child:fixture",
		Cmd:        []string{"/bin/sh", "-c", "sleep 1; exec /bin/true"},
		User:       "root",
		HostConfig: docker.HostConfig{NetworkMode: "none"},
	})
	fmt.Print("CASE_OK root_container_launch\n")
}
