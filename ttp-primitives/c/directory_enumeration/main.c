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
 *   deterministic and needs no setup. Uses opendir and readdir on Linux, and
 *   FindFirstFile and FindNextFile with the pattern C:\* on Windows.
 */

#ifdef _WIN32
#include <windows.h>

int main(void) {
    WIN32_FIND_DATA fd;
    HANDLE h = FindFirstFile("C:\\*", &fd);
    if (h == INVALID_HANDLE_VALUE) {
        return 1;
    }
    int entries = 0;
    do {
        entries++;
    } while (FindNextFile(h, &fd));
    FindClose(h);
    return entries > 0 ? 0 : 1;
}
#else
#include <dirent.h>

int main(void) {
    DIR *d = opendir("/");
    if (!d) {
        return 1;
    }
    int entries = 0;
    struct dirent *e;
    while ((e = readdir(d)) != 0) {
        entries++;
    }
    closedir(d);
    return entries > 0 ? 0 : 1;
}
#endif
