/*
 * TTP composite: memfd_execute
 *
 * Rule under test
 *   Name:     Fileless execution via memfd_create
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: Execution of a process whose executable image is backed by an
 *             anonymous in-memory file created with memfd_create.
 *
 * Behavior
 *   1. Create an anonymous in-memory file with memfd_create.
 *   2. Copy the helper binary /opt/coverage/helper into it.
 *   3. Execute the in-memory image and require its HELPER_OK output.
 *
 * Remarks
 *   C and C++ execute the memfd directly with fexecve; Go and Rust have no
 *   fexecve binding and instead execute it through /proc/self/fd/<n>, which
 *   the kernel resolves back to the in-memory file.
 */

#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"memfd_execute")) return 0;
    execute_helper(NULL,1);
    std::cout << "CASE_OK memfd_execute\n";
    return 0;
}
