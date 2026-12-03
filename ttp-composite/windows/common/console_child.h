// The owned console child is its own process group. Its process handle stays
// open through the shutdown request and subsequent exit check.
#pragma once
#include <windows.h>

static BOOL start_console_fixture(PROCESS_INFORMATION *child) {
    static const wchar_t image[] = L"C:\\lab\\fixtures\\keepass-mock\\KeePass.exe";
    wchar_t command[] = L"KeePass.exe --console-shutdown";
    STARTUPINFOW startup;
    ZeroMemory(&startup, sizeof(startup));
    startup.cb = sizeof(startup);
    if (!CreateProcessW(image, command, NULL, NULL, FALSE, CREATE_NEW_PROCESS_GROUP,
                        NULL, NULL, &startup, child)) return FALSE;
    CloseHandle(child->hThread);
    return TRUE;
}

static BOOL fixture_exited_ok(HANDLE process) {
    DWORD code = 1;
    return WaitForSingleObject(process, 10000) == WAIT_OBJECT_0 &&
           GetExitCodeProcess(process, &code) && code == 0;
}
