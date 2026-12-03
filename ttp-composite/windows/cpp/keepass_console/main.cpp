// Remote Thread Created In KeePass.EXE (530de1f5-9a4f-de84-01fd-77d76d53e31e)
#include "../../common/console_child.h"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "keepass_console\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    PROCESS_INFORMATION child{};
    if (!start_console_fixture(&child)) return 1;
    bool requested = false;
    for (int i = 0; i < 300; ++i) {
        std::error_code error;
        if (std::filesystem::exists("ready", error)) {
            if (mode == L"active") {
                requested = GenerateConsoleCtrlEvent(CTRL_BREAK_EVENT, child.dwProcessId);
            } else {
                std::ofstream finish("finish");
                finish.close();
                requested = finish.good();
            }
            break;
        }
        if (error || WaitForSingleObject(child.hProcess, 20) != WAIT_TIMEOUT) break;
    }
    const bool exited = fixture_exited_ok(child.hProcess);
    CloseHandle(child.hProcess);
    if (!requested || !exited) return 1;
    std::cout << child.dwProcessId << '\n';
    return 0;
}
