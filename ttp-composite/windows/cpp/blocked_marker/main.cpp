// Sysmon Blocked File Shredding (68f30671-6137-9dd2-97aa-cc8958cbd7cc)
#include <process.h>
#include <wchar.h>
#include <iostream>
#include <cstdio>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        std::cout << "blocked_marker\n";
        return 0;
    }
    if (argc != 4) return 2;
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    const wchar_t *tool = L"C:\\lab\\blocking-probe\\sdelete64.exe";
    const wchar_t *argument = active ? L"C:\\lab\\blocking-probe\\marker.txt" : L"-?";
    intptr_t child = _wspawnl(_P_NOWAIT, tool, tool, L"-accepteula", L"-nobanner",
                              argument, (const wchar_t *)0);
    int status;
    if (child == -1 || _cwait(&status, child, _WAIT_CHILD) == -1) return 1;
    printf("\nvendor_exit=%lu\n", (unsigned long)(unsigned int)status);
    return 0;
}
