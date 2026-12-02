#pragma once
#include <windows.h>
#include <stdio.h>

static int inspect_owned_child(int active) {
    STARTUPINFOW startup = {0};
    PROCESS_INFORMATION child = {0};
    startup.cb = sizeof(startup);
    const wchar_t *image = active ? L"C:\\lab\\fixtures\\command-actors\\calc.exe" : L"C:\\lab\\fixtures\\command-actors\\TelemetryCalculator.exe";
    if (!CreateProcessW(image, NULL,
                        NULL, NULL, FALSE, 0, NULL, NULL, &startup, &child)) return 1;
    CloseHandle(child.hThread);
    HANDLE observation = OpenProcess(PROCESS_ALL_ACCESS,
                                     FALSE, child.dwProcessId);
    DWORD observed = observation ? GetProcessId(observation) : 0;
    if (observation) CloseHandle(observation);
    DWORD wait = WaitForSingleObject(child.hProcess, 10000);
    CloseHandle(child.hProcess);
    if (wait != WAIT_OBJECT_0 || observed != child.dwProcessId) return 1;
    printf("%lu\n", (unsigned long)observed);
    return 0;
}
