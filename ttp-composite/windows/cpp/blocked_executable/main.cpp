// Sysmon Blocked Executable (5dd9120c-635f-ace4-6acf-d10a14229f19)
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc != 2) return 2;
    std::wstring_view mode(argv[1]);
    if (mode == L"--id") {
        std::cout << "blocked_executable\n";
        return 0;
    }
    if (mode != L"active" && mode != L"control") return 2;
    auto root = _wgetenv(L"SystemRoot");
    if (!root) return 2;
    auto source = std::filesystem::path(root) / L"System32" / L"hostname.exe";
    std::error_code error;
    if (std::filesystem::copy_file(source, mode == L"active" ? L"KnownRansomware.exe" : L"Allowed.exe", error)) return 0;
    std::cerr << "copy_file: " << error.message() << '\n';
    return 1;
}
