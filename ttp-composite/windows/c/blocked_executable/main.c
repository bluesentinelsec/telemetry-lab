// Sysmon Blocked Executable (5dd9120c-635f-ace4-6acf-d10a14229f19)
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
