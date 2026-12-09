/*
 * TTP composite: capable_container_launch
 *
 * Rule under test
 *   Name:     Launch Excessively Capable Container
 *   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
 *   Fires on: A container starting with an excessively capable permitted
 *             capability set (such as CAP_SYS_ADMIN), when it is not a
 *             recognized trusted or privileged image.
 *
 * Behavior
 *   1. Connect to the Docker Engine API socket at /var/run/docker.sock.
 *   2. Create and start a container from image
 *      telemetry-lab/deploy-child:fixture with CAP_SYS_ADMIN added and network
 *      mode none, running /bin/sh -c 'sleep 1; exec /bin/true'.
 *   3. Wait for the container to exit and delete it.
 *
 * Remarks
 *   Requires the Docker Engine socket mounted at /var/run/docker.sock and the
 *   fixture image prepared by the harness. The container's first process execs
 *   /bin/true after a one-second sleep, so the capable-container start is
 *   observed on that exec.
 */

#include "../internal/docker.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"capable_container_launch")) return 0;
    /* Through the Docker Engine API on the mounted Unix socket, deploy a container granted CAP_SYS_ADMIN,
       wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
       process after a second, as image entrypoint scripts do; each exec by the container's
       first process is a container start to the detector. */
    docker_deploy("{\"Image\":\"telemetry-lab/deploy-child:fixture\",\"Cmd\":[\"/bin/sh\",\"-c\",\"sleep 1; exec /bin/true\"],\"HostConfig\":{\"NetworkMode\":\"none\",\"CapAdd\":[\"SYS_ADMIN\"]}}");
    std::cout << "CASE_OK capable_container_launch\n";
    return 0;
}
