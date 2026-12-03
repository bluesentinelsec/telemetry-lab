// Observe the initial debugger event for the fixed child launched by this test.
#pragma once
#include <windows.h>

static const wchar_t worker[] = L"C:\\lab\\fixtures\\print-worker-mock\\spoolsv.exe";

static BOOL observe_initial_breakpoint(const PROCESS_INFORMATION *child) {
    if (!DebugActiveProcess(child->dwProcessId)) return FALSE;
    BOOL observed = FALSE;
    ULONGLONG end = GetTickCount64() + 5000;
    while (!observed && GetTickCount64() < end) {
        DEBUG_EVENT event;
        if (!WaitForDebugEvent(&event, 250)) {
            if (GetLastError() == ERROR_SEM_TIMEOUT) continue;
            break;
        }
        DWORD disposition = DBG_CONTINUE;
        if (event.dwDebugEventCode == CREATE_PROCESS_DEBUG_EVENT && event.u.CreateProcessInfo.hFile)
            CloseHandle(event.u.CreateProcessInfo.hFile);
        if (event.dwDebugEventCode == LOAD_DLL_DEBUG_EVENT && event.u.LoadDll.hFile)
            CloseHandle(event.u.LoadDll.hFile);
        if (event.dwDebugEventCode == EXCEPTION_DEBUG_EVENT) {
            observed = event.dwProcessId == child->dwProcessId && event.u.Exception.dwFirstChance &&
                       event.u.Exception.ExceptionRecord.ExceptionCode == EXCEPTION_BREAKPOINT;
            if (!observed) disposition = DBG_EXCEPTION_NOT_HANDLED;
        }
        if (!ContinueDebugEvent(event.dwProcessId, event.dwThreadId, disposition)) {
            observed = FALSE;
            break;
        }
    }
    return DebugActiveProcessStop(child->dwProcessId) && observed;
}

static BOOL launch_worker(PROCESS_INFORMATION *child) {
    STARTUPINFOW startup;
    ZeroMemory(&startup, sizeof(startup));
    startup.cb = sizeof(startup);
    wchar_t command[] = L"spoolsv.exe --worker-session";
    if (!CreateProcessW(worker, command, NULL, NULL, FALSE, 0, NULL, NULL, &startup, child)) return FALSE;
    CloseHandle(child->hThread);
    return TRUE;
}
