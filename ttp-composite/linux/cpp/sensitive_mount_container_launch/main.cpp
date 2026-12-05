// Target rule: Launch Sensitive Mount Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
