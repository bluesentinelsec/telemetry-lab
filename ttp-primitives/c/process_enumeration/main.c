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
 *   The primitive is read-only and opens no individual process. On Linux uses
 *   opendir and readdir and counts an entry when its first character is a
 *   digit.
 */

#ifdef _WIN32
#include <windows.h>
#include <tlhelp32.h>

int main(void) {
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snap == INVALID_HANDLE_VALUE) {
        return 1;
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
    return procs > 0 ? 0 : 1;
}
#else
#include <ctype.h>
#include <dirent.h>

int main(void) {
    DIR *proc = opendir("/proc");
    if (!proc) {
        return 1;
    }
    int pids = 0;
    struct dirent *e;
    while ((e = readdir(proc)) != 0) {
        if (isdigit((unsigned char)e->d_name[0])) {
            pids++;
        }
    }
    closedir(proc);
    return pids > 0 ? 0 : 1;
}
#endif
