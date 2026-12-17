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

int count_entries(const char* path) {
    std::error_code ec;
    int entries = 0;
    std::filesystem::directory_iterator it(path, ec), end;
    while (!ec && it != end) {
        entries++;
        it.increment(ec);
    }
    return ec ? -1 : entries;
}

#ifndef PRIMITIVE_UNIT_TEST
int main() {
#ifdef _WIN32
    return count_entries("C:\\") > 0 ? 0 : 1;
#else
    return count_entries("/") > 0 ? 0 : 1;
#endif
}
#endif
