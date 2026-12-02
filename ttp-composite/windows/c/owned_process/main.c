// Uncommon Process Access Rights For Target Image (0d9cc92d-3ed8-beeb-dea9-8447f14fc31e)
#include "../../common/owned_process.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("owned_process");
        return 0;
    }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    return inspect_owned_child(wcscmp(argv[1], L"active") == 0);
}
