/*
 * TTP composite: blocked_executable
 *
 * Rule under test
 *   Name:     Sysmon Blocked Executable
 *   Rule ID:  5dd9120c-635f-ace4-6acf-d10a14229f19
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Any Sysmon Event 27 (FileBlockExecutable) on the
 *             Microsoft-Windows-Sysmon/Operational channel.
 *
 * Behavior
 *   1. Copy C:\Windows\System32\hostname.exe to a new file named
 *      KnownRansomware.exe in the working directory.
 *
 * Remarks
 *   The harness configures Sysmon with a supplemental FileBlockExecutable rule
 *   covering the KnownRansomware.exe path, and it is that Sysmon block (not
 *   the program) that generates the Event 27 the rule matches; the copied
 *   bytes are the benign hostname.exe. The destination name
 *   KnownRansomware.exe is hard-coded for the active mode.
 */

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
