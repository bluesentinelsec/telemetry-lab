/*
 * TTP composite: image_name_fixture
 *
 * Rule under test
 *   Name:     DLL Sideloading Of ShellChromeAPI.DLL
 *   Rule ID:  48a951a7-a562-f985-7630-f8f242bf1f3c
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 7 (image load) where ImageLoaded ends with
 *             \ShellChromeAPI.dll.
 *
 * Behavior
 *   1. Map an absolute, test-owned copy named ShellChromeAPI.dll with
 *      LoadLibraryEx using DONT_RESOLVE_DLL_REFERENCES, so imports are not
 *      resolved and no entry point runs.
 *   2. Print the reported module path and free the library.
 *
 * Remarks
 *   The harness provides the ShellChromeAPI.dll copy, whose bytes are taken
 *   from System32\version.dll; the rule matches purely on the loaded module's
 *   filename.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"image_name_fixture", L"image_fixture");
}
