// Read the image name of the process this caller just started.
#pragma once
#include <windows.h>
#include <wchar.h>

static int query_fixture(BOOL active, DWORD *child_pid) {
    const wchar_t *image = active
        ? L"C:\\lab\\fixtures\\access120\\DavWWWRoot\\route.exe"
        : L"C:\\lab\\fixtures\\access120\\control\\route.exe";
    wchar_t command[] = L"route.exe --fixture";
    STARTUPINFOW startup = {0};
    PROCESS_INFORMATION child = {0};
    startup.cb = sizeof(startup);
    if (!CreateProcessW(image, command, NULL, NULL, FALSE, 0, NULL, NULL, &startup, &child)) return 1;
    CloseHandle(child.hThread);
    HANDLE query = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, child.dwProcessId);
    wchar_t observed[MAX_PATH];
    DWORD length = MAX_PATH;
    BOOL verified = query && QueryFullProcessImageNameW(query, 0, observed, &length)
                         && _wcsicmp(observed, image) == 0;
    if (query) CloseHandle(query);
    DWORD exit_code = 1;
    BOOL finished = WaitForSingleObject(child.hProcess, 10000) == WAIT_OBJECT_0
                     && GetExitCodeProcess(child.hProcess, &exit_code) && exit_code == 0;
    CloseHandle(child.hProcess);
    if (!verified || !finished) return 1;
    *child_pid = child.dwProcessId;
    return 0;
}
