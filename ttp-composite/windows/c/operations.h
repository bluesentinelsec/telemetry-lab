#include "../common/windows_ops.h"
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

static int run_case(int argc, wchar_t **argv, const wchar_t *name, const wchar_t *operation) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) { wprintf(L"%ls\n", name); return 0; }
    if (argc != 4) return 2;
    if (wcscmp(argv[1], L"control") == 0) return 0;
    if (wcscmp(argv[1], L"active") != 0) return 2;
    if (wcscmp(operation, L"copy") == 0) return copy_file(argv[2], argv[3]);
    if (wcscmp(operation, L"delete") == 0) return _wremove(argv[3]) != 0;
    if (wcscmp(operation, L"identity") == 0 || wcscmp(operation, L"mof") == 0)
        return launch_fixture(operation, argv[2]);
    return system_operation(operation, argv[2], argv[3]);
}
