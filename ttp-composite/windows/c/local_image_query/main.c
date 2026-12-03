// #120, local process image query.
#include "../../common/local_image_query.h"
#include <stdio.h>

int wmain(int argc, wchar_t **argv) {
    if (argc != 2) return 2;
    if (wcscmp(argv[1], L"--id") == 0) {
        puts("local_image_query");
        return 0;
    }
    if (wcscmp(argv[1], L"--fixture") == 0) {
        Sleep(2000);
        return 0;
    }
    BOOL active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    DWORD pid;
    if (query_fixture(active, &pid)) return 1;
    printf("%lu\n", (unsigned long)pid);
    return 0;
}
