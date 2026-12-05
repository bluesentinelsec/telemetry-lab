// Target rule: Launch Disallowed Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("disallowed_container_launch") {
        return;
    }
    // Through the Docker Engine API on the mounted Unix socket, deploy a container from an image repository outside the site allow-list,
    // wait for it to exit, and remove it. Its entrypoint shell replaces itself with the main
    // process after a second, as image entrypoint scripts do; each exec by the container's
    // first process is a container start to the detector.
    coverage_suite::docker_deploy("{\"Image\":\"telemetry-lab/unapproved:fixture\",\"Cmd\":[\"/bin/sh\",\"-c\",\"sleep 1; exec /bin/true\"],\"HostConfig\":{\"NetworkMode\":\"none\"}}");
    println!("CASE_OK disallowed_container_launch");
}
