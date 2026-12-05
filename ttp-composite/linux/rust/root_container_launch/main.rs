// Target rule: Container Run as Root User
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("root_container_launch") {
        return;
    }
    // Through the Docker Engine API on the mounted Unix socket, deploy a container whose main process runs as root,
    // wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
    // process after a second, as image entrypoint scripts do; each exec by the container's
    // first process is a container start to the detector.
    coverage_suite::docker_deploy("{\"Image\":\"telemetry-lab/deploy-child:fixture\",\"Cmd\":[\"/bin/sh\",\"-c\",\"sleep 1; exec /bin/true\"],\"User\":\"root\",\"HostConfig\":{\"NetworkMode\":\"none\"}}");
    println!("CASE_OK root_container_launch");
}
