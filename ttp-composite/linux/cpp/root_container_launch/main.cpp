/*
 * TTP composite: root_container_launch
 *
 * Rule under test
 *   Name:     Container Run as Root User
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: The first process (vpid 1) of a container runs as the root user
 *             (uid 0).
 *
 * Behavior
 *   1. Over the Docker Engine API on the mounted /var/run/docker.sock, create
 *      a container from image telemetry-lab/deploy-child:fixture running
 *      /bin/sh -c "sleep 1; exec /bin/true" as user root with network mode
 *      none.
 *   2. Start the container, wait for it to exit, and delete it.
 *
 * Remarks
 *   Relies on the Docker socket mounted into the container and the prebuilt
 *   telemetry-lab/deploy-child:fixture image staged by the harness. The rule
 *   is disabled upstream and enabled by the evaluation profile.
 */

#include "../internal/docker.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"root_container_launch")) return 0;
    /* Through the Docker Engine API on the mounted Unix socket, deploy a container whose main process runs as root,
       wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
       process after a second, as image entrypoint scripts do; each exec by the container's
       first process is a container start to the detector. */
    docker_deploy("{\"Image\":\"telemetry-lab/deploy-child:fixture\",\"Cmd\":[\"/bin/sh\",\"-c\",\"sleep 1; exec /bin/true\"],\"User\":\"root\",\"HostConfig\":{\"NetworkMode\":\"none\"}}");
    std::cout << "CASE_OK root_container_launch\n";
    return 0;
}
