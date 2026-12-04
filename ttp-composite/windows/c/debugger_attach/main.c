// Remote Thread Creation In Uncommon Target Image (43e75355-271c-2069-4eca-cc2e117f8510)
// Observe the Windows initial debugger breakpoint in our own mock print worker.
#include "../../common/debugger_attach.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) { puts("debugger_attach"); return 0; }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    BOOL active = wcscmp(argv[1], L"active") == 0;
    PROCESS_INFORMATION child;
    if (!launch_worker(&child)) return 1;
    ULONGLONG end = GetTickCount64() + 5000;
    while (GetFileAttributesW(L"ready") == INVALID_FILE_ATTRIBUTES && GetTickCount64() < end)
        if (WaitForSingleObject(child.hProcess, 20) != WAIT_TIMEOUT) break;
    BOOL ok = GetFileAttributesW(L"ready") != INVALID_FILE_ATTRIBUTES &&
              (!active || observe_initial_breakpoint(&child));
    FILE *finish = fopen("finish", "wb");
    if (!finish || fclose(finish)) ok = FALSE;
    DWORD code = 1;
    if (WaitForSingleObject(child.hProcess, 5000) != WAIT_OBJECT_0 ||
        !GetExitCodeProcess(child.hProcess, &code) || code != 0) ok = FALSE;
    CloseHandle(child.hProcess);
    if (!ok) return 1;
    printf("%lu %s\n", child.dwProcessId, active ? "breakpoint" : "control");
    return 0;
}
