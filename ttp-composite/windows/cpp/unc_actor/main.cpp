// Rundll32 UNC Path Execution (7c2fc809-0fe9-8c6c-f4fe-a91dbe65ad8d)
#include <process.h>
#include <wchar.h>
#include <iostream>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        std::cout << "unc_actor\n";
        return 0;
    }
    if (argc != 4) return 2;
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    const wchar_t *actor = L"C:\\lab\\fixtures\\command-actors\\rundll32.exe";
    return _wspawnl(_P_WAIT, actor, actor, L"--escaped-path", (active ? L"\\\\\\\\localhost\\\\TelemetryLabMarkers\\\\marker.txt" : L"C:\\\\lab\\\\fixtures\\\\command-actors\\\\share\\\\marker.txt"), (const wchar_t *)0) == 0 ? 0 : 1;
}
