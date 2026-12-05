// Target rule: GPU Management Tool Run in Container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"gpu_tool_execution")) return 0;
    /* Run the benign helper, staged before capture as the GPU management tool. */
    const char *args[] = {"nvidia-smi", nullptr};
    run_helper("/opt/lab-victim/nvidia-smi", args);
    std::cout << "CASE_OK gpu_tool_execution\n";
    return 0;
}
