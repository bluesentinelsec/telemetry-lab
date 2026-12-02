// Suspicious Rundll32 Invoking Inline VBScript (dae9779c-fe12-38e4-9c6f-efeca1022e9f)
#include <process.h>
#include <wchar.h>
#include <iostream>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        std::cout << "registry_actor\n";
        return 0;
    }
    if (argc != 4) return 2;
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    const wchar_t *actor = L"C:\\lab\\fixtures\\command-actors\\rundll32.exe";
    return _wspawnl(_P_WAIT, actor, actor, L"Execute", (active ? L"RegRead" : L"ReadValue"), L"window.close", (const wchar_t *)0) == 0 ? 0 : 1;
}
