// PUA - System Informer Driver Load (9cc77576-9e50-d2d5-4b29-ecb2adc0764a)
#include "../../common/fixed_driver.h"
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "driver_name\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    return start_fixture_driver();
}
