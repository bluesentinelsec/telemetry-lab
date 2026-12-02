#include "../windows_ops.h"
#include <fstream>
#include <filesystem>
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc != 5) return 2;
    std::wstring_view mode(argv[1]), operation(argv[2]);
    if (mode == L"control") return 0;
    if (mode != L"active") return 2;
    std::error_code error;
    if (operation == L"copy") {
        // Stream I/O copies the requested bytes, including into NTFS streams.
        std::ifstream input(std::filesystem::path(argv[3]), std::ios::binary);
        std::ofstream output(std::filesystem::path(argv[4]), std::ios::binary);
        if (!input || !output) return 1;
        output << input.rdbuf();
        output.close();
        return input.bad() || !output;
    }
    if (operation == L"delete") return !std::filesystem::remove(argv[4], error) || error;
    return system_operation(argv[2], argv[3], argv[4]);
}
