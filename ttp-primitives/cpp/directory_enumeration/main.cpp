/*
 * TTP primitive: directory_enumeration
 *
 *   List the entries of a directory, exercising the directory-read telemetry
 *   path.
 *
 * Behavior
 *   1. Open the filesystem root directory (/ on Linux, C:\ on Windows).
 *   2. Read every entry in it and count them.
 *   3. Exit 0 if at least one entry is read, nonzero otherwise.
 *
 * Remarks
 *   The root directory is always present and is only read, so the primitive is
 *   deterministic and needs no setup. Uses
 *   std::filesystem::directory_iterator, a C++ standard-library facility, so
 *   libstdc++ or libc++ is linked naturally and no explicit anchor is needed.
 */

#include <filesystem>

int main() {
    std::error_code ec;
    int entries = 0;
#ifdef _WIN32
    const char* root = "C:\\";
#else
    const char* root = "/";
#endif
    for (const auto& entry : std::filesystem::directory_iterator(root, ec)) {
        (void)entry;
        entries++;
    }
    if (ec) {
        return 1;
    }
    return entries > 0 ? 0 : 1;
}
