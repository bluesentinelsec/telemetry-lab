// Potentially Suspicious Command Targeting Teams Sensitive Files (667777ac-31ae-30d8-67a9-d89195393282)
#include "../../common/teams_marker_child.h"
#include <array>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "teams_storage_marker\n";
        return 0;
    }
    if (argc == 3 && std::wstring_view(argv[1]) == L"--read-marker" && std::wstring_view(argv[2]) == TEAMS_MARKER) {
        std::ifstream input(std::filesystem::path(TEAMS_MARKER), std::ios::binary);
        std::array<char, 32> marker;
        if (!input.read(marker.data(), marker.size()) || input.peek() != std::char_traits<char>::eof() || input.bad()) return 1;
        std::cout.write(marker.data(), marker.size());
        return !std::cout;
    }
    if (argc != 4) return 2;
    if (std::wstring_view(argv[1]) == L"control") return 0;
    return std::wstring_view(argv[1]) == L"active" ? launch_marker_reader() : 2;
}
