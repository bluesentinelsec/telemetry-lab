#include "../windows_ops.h"
#include <stdio.h>
#include <wchar.h>

/* The harness supplies one owned source and destination per attempt. */
static int copy_file(const wchar_t *source, const wchar_t *destination) {
    FILE *input = _wfopen(source, L"rb");
    if (!input) return 1;
    FILE *output = _wfopen(destination, L"wb");
    if (!output) { fclose(input); return 1; }
    char block[8192];
    size_t count;
    int failed = 0;
    while ((count = fread(block, 1, sizeof block, input)) > 0) {
        if (fwrite(block, 1, count, output) != count) { failed = 1; break; }
    }
    failed |= ferror(input) != 0;
    failed |= fclose(input) != 0;
    failed |= fclose(output) != 0;
    return failed;
}

int wmain(int argc, wchar_t **argv) {
    if (argc != 5) return 2;
    if (wcscmp(argv[1], L"control") == 0) return 0;
    if (wcscmp(argv[1], L"active") != 0) return 2;
    if (wcscmp(argv[2], L"copy") == 0) return copy_file(argv[3], argv[4]);
    if (wcscmp(argv[2], L"delete") == 0) return _wremove(argv[4]) != 0;
    return system_operation(argv[2], argv[3], argv[4]);
}
