// Driver Load From A Temporary Directory (6e113a88-e5eb-817d-0a60-60378ae464b9)
#include "../../common/fixed_driver.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("driver_temp");
        return 0;
    }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    return start_fixture_driver();
}
