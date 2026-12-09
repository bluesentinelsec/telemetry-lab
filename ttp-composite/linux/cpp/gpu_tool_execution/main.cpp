/*
 * TTP composite: gpu_tool_execution
 *
 * Rule under test
 *   Name:     GPU Management Tool Run in Container
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A process whose name is a GPU management tool (such as
 *             nvidia-smi or rocm-smi) being spawned inside a container.
 *
 * Behavior
 *   1. Execute /opt/lab-victim/nvidia-smi and read its output.
 *
 * Remarks
 *   The file is the benign helper staged by the harness as nvidia-smi so the
 *   process name matches the GPU-tool list.
 */

#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"gpu_tool_execution")) return 0;
    /* Run the benign helper, staged before capture as the GPU management tool. */
    const char *args[] = {"nvidia-smi", nullptr};
    run_helper("/opt/lab-victim/nvidia-smi", args);
    std::cout << "CASE_OK gpu_tool_execution\n";
    return 0;
}
