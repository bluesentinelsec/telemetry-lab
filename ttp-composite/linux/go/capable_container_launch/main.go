// Target rule: Launch Excessively Capable Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/docker"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
)

func main() {
	if !fixture.Begin("capable_container_launch") {
		return
	}
	// Through the Docker Engine API on the mounted Unix socket, deploy a container granted CAP_SYS_ADMIN,
	// wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
	// process after a second, as image entrypoint scripts do; each exec by the container's
	// first process is a container start to the detector.
	docker.Deploy(docker.CreateRequest{
		Image:      "telemetry-lab/deploy-child:fixture",
		Cmd:        []string{"/bin/sh", "-c", "sleep 1; exec /bin/true"},
		HostConfig: docker.HostConfig{NetworkMode: "none", CapAdd: []string{"SYS_ADMIN"}},
	})
	fmt.Print("CASE_OK capable_container_launch\n")
}
