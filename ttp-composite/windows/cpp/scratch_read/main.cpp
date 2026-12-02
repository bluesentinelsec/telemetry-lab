// Potential Defense Evasion Via Raw Disk Access By Uncommon Tools (f4ca1a32-116e-1b6b-6d74-233983928c00)
#include "../../common/scratch_read.h"
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "scratch_read\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    return compare_scratch_sector(mode == L"active");
}
