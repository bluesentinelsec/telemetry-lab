/*
 * TTP primitive: file_io
 *
 *   Write a temporary file and read it back, exercising the file-I/O telemetry
 *   family.
 *
 * Behavior
 *   1. Create a file in the system temporary directory.
 *   2. Write the 14 bytes "telemetry-lab\n" to it.
 *   3. Read the contents back.
 *   4. Delete the file.
 *
 * Remarks
 *   The primitive creates its own file, so it takes no arguments and depends
 *   on no existing state. Uses tmpfile(), so the file name is chosen by the C
 *   library and the library, not the program, deletes the file. Reads back
 *   through the same open stream after rewind (one fread of up to 32 bytes)
 *   instead of closing and reopening the file.
 */

#include <stdio.h>

int main(void) {
    FILE *f = tmpfile();
    if (!f) {
        return 1;
    }
    const char *msg = "telemetry-lab\n";
    if (fwrite(msg, 1, 14, f) != 14) {
        fclose(f);
        return 1;
    }
    rewind(f);
    char buf[32];
    fread(buf, 1, sizeof buf, f);
    fclose(f);
    return 0;
}
