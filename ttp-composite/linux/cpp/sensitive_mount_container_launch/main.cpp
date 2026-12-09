/*
 * TTP composite: sensitive_mount_container_launch
 *
 * Rule under test
 *   Name:     Launch Sensitive Mount Container
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: The first process of a container starts in a container that has
 *             a mount from a sensitive host path (such as the Docker socket).
 *
 * Behavior
 *   1. Over the Docker Engine API on the mounted /var/run/docker.sock, create
 *      a container from image telemetry-lab/deploy-child:fixture running
 *      /bin/sh -c "sleep 1; exec /bin/true" with network mode none and a
 *      read-only bind mount of /var/run/docker.sock.
 *   2. Start the container, wait for it to exit, and delete it.
 *
 * Remarks
 *   Relies on the Docker socket mounted into the container and the prebuilt
 *   telemetry-lab/deploy-child:fixture image staged by the harness.
 */

#include "../internal/docker.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"sensitive_mount_container_launch")) return 0;
    /* Through the Docker Engine API on the mounted Unix socket, deploy a container with the Docker socket mounted,
       wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
       process after a second, as image entrypoint scripts do; each exec by the container's
       first process is a container start to the detector. */
    docker_deploy("{\"Image\":\"telemetry-lab/deploy-child:fixture\",\"Cmd\":[\"/bin/sh\",\"-c\",\"sleep 1; exec /bin/true\"],\"HostConfig\":{\"NetworkMode\":\"none\",\"Binds\":[\"/var/run/docker.sock:/var/run/docker.sock:ro\"]}}");
    std::cout << "CASE_OK sensitive_mount_container_launch\n";
    return 0;
}
