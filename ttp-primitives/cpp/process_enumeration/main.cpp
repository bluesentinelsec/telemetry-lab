/*
 * TTP primitive: process_enumeration
 *
 *   Enumerate the running processes, exercising the process-table read path.
 *
 * Behavior
 *   1. On Linux, open /proc, read its entries, and count the numeric
 *      process-ID entries.
 *   2. On Windows, take a Toolhelp process snapshot (CreateToolhelp32Snapshot
 *      with TH32CS_SNAPPROCESS) and count the entries returned by walking it
 *      with Process32First and Process32Next.
 *   3. Exit 0 if at least one process is counted, nonzero otherwise.
 *
 * Remarks
 *   The primitive is read-only and opens no individual process. Uses the same
 *   platform calls and all-digit test as the C implementation. The code
 *   calls only raw platform APIs and uses no C++ standard-library type, so a
 *   namespace-scope std::string (stdlib_anchor) forces libstdc++ or libc++ to
 *   be linked; cpp/empty/main.cpp gives the full rationale.
 */

#include <string>
#ifdef _WIN32
#include <windows.h>
#include <tlhelp32.h>
#else
#include <cstring>
#include <dirent.h>
#endif

// Substrate anchor: forces the C++ standard library to be linked. See
// empty/main.cpp for the full rationale.
static std::string stdlib_anchor;

#ifdef _WIN32
int count_processes(void) {
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snap == INVALID_HANDLE_VALUE) {
        return -1;
    }
    PROCESSENTRY32 pe;
    pe.dwSize = sizeof pe;
    int procs = 0;
    if (Process32First(snap, &pe)) {
        do {
            procs++;
        } while (Process32Next(snap, &pe));
    }
    CloseHandle(snap);
    return procs;
}
#else
int count_processes(const char *path) {
    DIR* proc = opendir(path);
    if (!proc) {
        return -1;
    }
    int pids = 0;
    struct dirent* e;
    while ((e = readdir(proc)) != nullptr) {
        const auto digits = std::strspn(e->d_name, "0123456789");
        if (digits > 0 && e->d_name[digits] == '\0') {
            pids++;
        }
    }
    closedir(proc);
    return pids;
}
#endif

#ifndef PRIMITIVE_UNIT_TEST
int main() {
#ifdef _WIN32
    return count_processes() > 0 ? 0 : 1;
#else
    return count_processes("/proc") > 0 ? 0 : 1;
#endif
}
#endif
