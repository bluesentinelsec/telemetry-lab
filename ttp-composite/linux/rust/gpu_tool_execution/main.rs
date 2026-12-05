// Target rule: GPU Management Tool Run in Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
fn main() {
    if !coverage_suite::begin("gpu_tool_execution") {
        return;
    }
    // Run the benign helper, staged before capture as the GPU management tool.
    coverage_suite::run_helper("/opt/lab-victim/nvidia-smi", &["nvidia-smi"]);
    println!("CASE_OK gpu_tool_execution");
}
