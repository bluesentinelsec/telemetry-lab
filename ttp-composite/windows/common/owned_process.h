#pragma once
#include <windows.h>
#include <stdio.h>

static int inspect_owned_child(int active) {
    STARTUPINFOW startup = {0};
    PROCESS_INFORMATION child = {0};
    startup.cb = sizeof(startup);
    if (!CreateProcessW(L"C:\\lab\\fixtures\\command-actors\\calc.exe", NULL,
                        NULL, NULL, FALSE, 0, NULL, NULL, &startup, &child)) return 1;
    CloseHandle(child.hThread);
    HANDLE observation = OpenProcess(active ? PROCESS_ALL_ACCESS : PROCESS_QUERY_LIMITED_INFORMATION,
                                     FALSE, child.dwProcessId);
    DWORD observed = observation ? GetProcessId(observation) : 0;
    if (observation) CloseHandle(observation);
    DWORD wait = WaitForSingleObject(child.hProcess, 10000);
    CloseHandle(child.hProcess);
    if (wait != WAIT_OBJECT_0 || observed != child.dwProcessId) return 1;
    printf("%lu\n", (unsigned long)observed);
    return 0;
}
