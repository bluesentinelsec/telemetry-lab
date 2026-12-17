/*
 * TTP primitive: file_io
 *
 *   Write a temporary file and read it back, exercising the file-I/O telemetry
 *   family.
 *
 * Behavior
 *   1. Create a file in the system temporary directory.
 *   2. Write the 14 bytes "telemetry-lab\n" to it and close it.
 *   3. Reopen the file and read the contents back.
 *   4. Delete the file.
 *
 * Remarks
 *   The primitive creates its own file, so it takes no arguments and depends
 *   on no existing state. Uses the fixed name ttp_file_io.dat, with fopen,
 *   fwrite, fread, fclose and remove from the C library. The C library has no
 *   call for the temporary directory, so it is taken from TMPDIR (default
 *   /tmp) on Linux and from GetTempPath on Windows.
 */

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#ifdef _WIN32
#include <windows.h>
#endif

#define FILE_NAME "ttp_file_io.dat"

/* Build the path of the primitive's file in the system temporary directory. */
static int temp_file_path(char *path, size_t size) {
#ifdef _WIN32
    char dir[MAX_PATH + 1];
    DWORD length = GetTempPathA(sizeof dir, dir); /* ends with a backslash */
    if (length == 0 || length >= sizeof dir) {
        return 0;
    }
    int written = snprintf(path, size, "%s%s", dir, FILE_NAME);
#else
    const char *dir = getenv("TMPDIR");
    if (!dir || !*dir) {
        dir = "/tmp";
    }
    int written = snprintf(path, size, "%s/%s", dir, FILE_NAME);
#endif
    return written > 0 && (size_t)written < size;
}

int main(void) {
    char path[4096];
    if (!temp_file_path(path, sizeof path)) {
        return 1;
    }

    static const char msg[] = "telemetry-lab\n";
    const size_t length = sizeof msg - 1;
    FILE *out = fopen(path, "wb");
    if (!out) {
        return 1;
    }
    int ok = fwrite(msg, 1, length, out) == length;
    ok = fclose(out) == 0 && ok;
    if (!ok) {
        return 1;
    }

    FILE *in = fopen(path, "rb");
    if (!in) {
        return 1;
    }
    char buf[32];
    size_t got = fread(buf, 1, sizeof buf, in);
    ok = !ferror(in) && got == length && memcmp(buf, msg, length) == 0;
    fclose(in);
    return remove(path) == 0 && ok ? 0 : 1;
}
