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

#include <stdio.h>
#include <wchar.h>
#include <windows.h>

int wmain(int argc, wchar_t **argv) {
    if (argc != 2) return 2;
    if (wcscmp(argv[1], L"--id") == 0) {
        puts("blocked_executable");
        return 0;
    }
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    wchar_t source[MAX_PATH];
    UINT length = GetSystemDirectoryW(source, MAX_PATH);
    const wchar_t suffix[] = L"\\hostname.exe";
    if (!length || length + sizeof(suffix)/sizeof(*suffix) > MAX_PATH) return 2;
    wcscpy(source + length, suffix);
    if (CopyFileW(source, active ? L"KnownRansomware.exe" : L"Allowed.exe", TRUE)) return 0;
    DWORD error = GetLastError();
    fprintf(stderr, "CopyFileW error %lu\n", error);
    return 1;
}
