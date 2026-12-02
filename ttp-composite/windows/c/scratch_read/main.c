// Potential Defense Evasion Via Raw Disk Access By Uncommon Tools (f4ca1a32-116e-1b6b-6d74-233983928c00)
#include "../../common/scratch_read.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("scratch_read");
        return 0;
    }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    return compare_scratch_sector(wcscmp(argv[1], L"active") == 0);
}
