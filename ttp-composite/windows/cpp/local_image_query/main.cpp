/*
 * TTP composite: local_image_query
 *
 * Rule under test
 *   Name:     Potential Exploitation of RCE Vulnerability CVE-2025-33053 -
 *             Process Access
 *   Rule ID:  a326b83d-b560-be08-8200-0f2cd7ab7ac7
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 10 (process access) where SourceImage is
 *             iediagcmd.exe or CustomShellHost.exe and TargetImage is on a
 *             UNC/DavWWWRoot path and ends with one of the listed tools such
 *             as \route.exe.
 *
 * Behavior
 *   1. Start C:\lab\fixtures\access120\DavWWWRoot\route.exe with command line
 *      route.exe --fixture.
 *   2. Open that child with PROCESS_QUERY_LIMITED_INFORMATION and read back
 *      its full image path.
 *
 * Remarks
 *   The harness copies the measured program to
 *   C:\Windows\System32\CustomShellHost.exe and runs that copy, and also
 *   copies it to C:\lab\fixtures\access120\DavWWWRoot\route.exe as the target;
 *   both the matching SourceImage name and the DavWWWRoot target path are
 *   supplied by the harness. This case is driven by the process-access-120
 *   PowerShell harness, not run_native.py.
 */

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
