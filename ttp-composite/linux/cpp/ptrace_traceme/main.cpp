/*
 * TTP composite: ptrace_traceme
 *
 * Rule under test
 *   Name:     PTRACE anti-debug attempt
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A ptrace syscall carrying the PTRACE_TRACEME request.
 *
 * Behavior
 *   1. Fork a child that calls ptrace(PTRACE_TRACEME).
 *
 * Remarks
 *   C, C++ and Rust fork a child that calls PTRACE_TRACEME and exits; Go
 *   issues PTRACE_TRACEME through its fork/exec path and then execs the lab
 *   helper, so the Go child additionally performs an execve.
 */

#include "../internal/common.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"ptrace_traceme")) return 0;
    pid_t pid=fork(); CHECK(pid >= 0);
    if (!pid) { CHECK(ptrace(PTRACE_TRACEME,0,NULL,NULL) == 0); _exit(0); }
    child_ok(pid);
    std::cout << "CASE_OK ptrace_traceme\n";
    return 0;
}
