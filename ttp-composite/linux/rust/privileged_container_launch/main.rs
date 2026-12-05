// Target rule: Launch Privileged Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("privileged_container_launch") {
        return;
    }
    // Through the Docker Engine API on the mounted Unix socket, deploy a privileged container,
    // wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
    // process after a second, as image entrypoint scripts do; each exec by the container's
    // first process is a container start to the detector.
    coverage_suite::docker_deploy("{\"Image\":\"telemetry-lab/deploy-child:fixture\",\"Cmd\":[\"/bin/sh\",\"-c\",\"sleep 1; exec /bin/true\"],\"HostConfig\":{\"NetworkMode\":\"none\",\"Privileged\":true}}");
    println!("CASE_OK privileged_container_launch");
}
