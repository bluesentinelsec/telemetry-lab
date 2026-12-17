#pragma once

// Shared Catch2 support for the C and C++ primitive test suites.
//
// Smoke tests launch the real executable. query_tests.c also tests query
// routines directly, and test_primitives.py observes the staged binaries.

#include <cstdlib>
#include <string>

#ifndef _WIN32
#include <sys/wait.h>
#endif

namespace telemetry_lab {

// Runs a primitive binary and returns its exit code, or -1 if it did not exit
// normally (killed by a signal, failed to launch).
inline int run_primitive(const std::string& path) {
    const std::string command = "\"" + path + "\"";
    const int status = std::system(command.c_str());

#ifdef _WIN32
    return status;
#else
    if (WIFEXITED(status)) {
        return WEXITSTATUS(status);
    }
    return -1;
#endif
}

}  // namespace telemetry_lab
