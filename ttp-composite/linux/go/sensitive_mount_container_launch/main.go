// Target rule: Launch Sensitive Mount Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
