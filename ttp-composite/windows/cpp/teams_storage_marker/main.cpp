/*
 * TTP composite: teams_storage_marker
 *
 * Rule under test
 *   Name:     Potentially Suspicious Command Targeting Teams Sensitive Files
 *   Rule ID:  667777ac-31ae-30d8-67a9-d89195393282
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 where the command line contains
 *             \Microsoft\Teams\Local Storage\leveldb (or
 *             \Microsoft\Teams\Cookies), excluding the legitimate
 *             \Microsoft\Teams\current\Teams.exe image.
 *
 * Behavior
 *   1. Start a child process using the program's own image with the
 *      command-line arguments --read-marker "fixture\Microsoft\Teams\Local
 *      Storage\leveldb\telemetry-marker.txt".
 *   2. The child reads telemetry-marker.txt under that Teams storage path and
 *      writes its 32-byte contents to stdout.
 *
 * Remarks
 *   The harness creates the marker file under a test-owned
 *   fixture\Microsoft\Teams\Local Storage\leveldb directory in the working
 *   directory; only the child process receives the Teams path, and the rule
 *   matches that child's command line.
 */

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
