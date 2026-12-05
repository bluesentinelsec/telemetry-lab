// Target rule: Exfiltrating Artifacts via Kubernetes Control Plane
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
use std::io::Write;
use std::os::unix::process::CommandExt;
fn main() {
    if !coverage_suite::begin("entrypoint_tar_read") {
        return;
    }
    // Become tar in place, as `kubectl cp` does through the container runtime, and archive
    // the fixture directory. tar's exit status is this program's; zero proves every file
    // was read. The marker precedes the exec because nothing runs after it.
    println!("CASE_OK entrypoint_tar_read");
    std::io::stdout().flush().unwrap();
    let err = std::process::Command::new("/usr/bin/tar")
        .arg0("tar")
        .args(["-cf", "/tmp/lab/exfil.tar", "-C", "/tmp/lab", "transfer"])
        .exec();
    panic!("{err}");
}
