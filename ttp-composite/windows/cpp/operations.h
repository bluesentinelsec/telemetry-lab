#include "../common/windows_ops.h"
#include <fstream>
#include <filesystem>
#include <iostream>
#include <string_view>

static int run_case(int argc, wchar_t **argv, const wchar_t *name, const wchar_t *op) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::wcout << name << std::endl;
        return 0;
    }
    if (argc != 4) return 2;
    std::wstring_view mode(argv[1]), operation(op);
    if (mode == L"control") return 0;
    if (mode != L"active") return 2;
    std::error_code error;
    if (operation == L"copy") {
        // Stream I/O copies the requested bytes, including into NTFS streams.
        std::ifstream input(std::filesystem::path(argv[2]), std::ios::binary);
        std::ofstream output(std::filesystem::path(argv[3]), std::ios::binary);
        if (!input || !output) return 1;
        output << input.rdbuf();
        output.close();
        return input.bad() || !output;
    }
    if (operation == L"delete") return !std::filesystem::remove(argv[3], error) || error;
    if (operation == L"identity" || operation == L"mof") return launch_fixture(op, argv[2]);
    return system_operation(op, argv[2], argv[3]);
}
