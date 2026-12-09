/*
 * TTP composite: privileged_container_launch
 *
 * Rule under test
 *   Name:     Launch Privileged Container
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: The first process starting inside a newly started privileged
 *             container.
 *
 * Behavior
 *   1. Connect to the Docker Engine API on /var/run/docker.sock.
 *   2. Create a privileged container from image
 *      telemetry-lab/deploy-child:fixture with command /bin/sh -c "sleep 1;
 *      exec /bin/true" and network mode none.
 *   3. Start it, wait for it to exit, then remove it.
 *
 * Remarks
 *   Requires the Docker socket at /var/run/docker.sock and the deploy-child
 *   image, prepared by the harness. The detected container start is the
 *   launched privileged container, not the composite itself; its entrypoint
 *   shell execs /bin/true, and each exec by the container's init process is a
 *   container start to the detector.
 */

#include "../internal/docker.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"privileged_container_launch")) return 0;
    /* Through the Docker Engine API on the mounted Unix socket, deploy a privileged container,
       wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
       process after a second, as image entrypoint scripts do; each exec by the container's
       first process is a container start to the detector. */
    docker_deploy("{\"Image\":\"telemetry-lab/deploy-child:fixture\",\"Cmd\":[\"/bin/sh\",\"-c\",\"sleep 1; exec /bin/true\"],\"HostConfig\":{\"NetworkMode\":\"none\",\"Privileged\":true}}");
    std::cout << "CASE_OK privileged_container_launch\n";
    return 0;
}
