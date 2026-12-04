// Remote Thread Creation In Uncommon Target Image (43e75355-271c-2069-4eca-cc2e117f8510)
// Observe the initial debugger breakpoint in the fixed mock print worker.
#include "../../common/debugger_attach.h"
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string_view>
#include <thread>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "debugger_attach\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;

    PROCESS_INFORMATION child{};
    if (!launch_worker(&child)) return 1;
    std::error_code error;
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(5);
    while (!std::filesystem::exists("ready", error) && !error && std::chrono::steady_clock::now() < deadline)
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
    const bool observed = std::filesystem::exists("ready", error) && !error &&
                          (mode == L"control" || observe_initial_breakpoint(&child));
    std::ofstream finish("finish", std::ios::binary);
    finish.close();
    DWORD code = 1;
    const bool closed = WaitForSingleObject(child.hProcess, 5000) == WAIT_OBJECT_0 &&
                        GetExitCodeProcess(child.hProcess, &code) && code == 0;
    CloseHandle(child.hProcess);
    if (!observed || !finish || !closed) return 1;
    std::cout << child.dwProcessId << (mode == L"active" ? " breakpoint\n" : " control\n");
    return 0;
}
