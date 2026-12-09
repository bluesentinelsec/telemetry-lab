/*
 * TTP composite: debugger_attach
 *
 * Rule under test
 *   Name:     Remote Thread Creation In Uncommon Target Image
 *   Rule ID:  43e75355-271c-2069-4eca-cc2e117f8510
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 8 (create remote thread) where TargetImage ends
 *             with \spoolsv.exe (among other listed images) and the source
 *             image is not one of the filtered legitimate processes.
 *
 * Behavior
 *   1. Start C:\lab\fixtures\print-worker-mock\spoolsv.exe with command line
 *      spoolsv.exe --worker-session and wait for it to drop a ready marker.
 *   2. Attach to the worker as a debugger with DebugActiveProcess and continue
 *      debug events until the worker's initial breakpoint exception is
 *      observed, then detach.
 *   3. Write a finish marker and wait for the worker to exit.
 *
 * Remarks
 *   The remote thread into spoolsv.exe is the break-in thread Windows injects
 *   when a debugger attaches, not a thread the program creates explicitly. The
 *   mock print worker is a lab fixture at a fixed path.
 */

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
