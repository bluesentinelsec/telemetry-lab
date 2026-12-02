// Raspberry Robin Initial Execution From External Drive (86be35b0-e5e9-6514-3c8e-c58517919433)
#include <process.h>
#include <wchar.h>
#include <iostream>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        std::cout << "package_actor\n";
        return 0;
    }
    if (argc != 4) return 2;
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    const wchar_t *actor = L"C:\\lab\\fixtures\\command-actors\\cmd.exe";
    return _wspawnl(_P_WAIT, actor, actor, L"/r", (active ? L"package.usb" : L"package.txt"), (const wchar_t *)0) == 0 ? 0 : 1;
}
