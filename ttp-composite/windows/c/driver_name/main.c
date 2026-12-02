// PUA - System Informer Driver Load (9cc77576-9e50-d2d5-4b29-ecb2adc0764a)
#include "../../common/fixed_driver.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("driver_name");
        return 0;
    }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    return start_fixture_driver();
}
