// Potential Exploitation of RCE Vulnerability CVE-2025-33053 - Process Access (a326b83d-b560-be08-8200-0f2cd7ab7ac7)
// #120, local process image query.
#include "../../common/local_image_query.h"
#include <chrono>
#include <iostream>
#include <string_view>
#include <thread>

int wmain(int argc, wchar_t **argv) {
    if (argc != 2) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode == L"--id") {
        std::cout << "local_image_query\n";
        return 0;
    }
    if (mode == L"--fixture") {
        std::this_thread::sleep_for(std::chrono::seconds(2));
        return 0;
    }
    if (mode != L"active" && mode != L"control") return 2;
    DWORD pid;
    if (query_fixture(mode == L"active", &pid)) return 1;
    std::cout << pid << '\n';
    return 0;
}
