// Process Deletion of Its Own Executable (766801b0-43ea-0fe5-ea5c-5a63415dceea)
#include <process.h>
#include <wchar.h>
#include <iostream>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        std::cout << "retained_marker\n";
        return 0;
    }
    if (argc != 4) return 2;
    const int active = wcscmp(argv[1], L"active") == 0;
    if (!active && wcscmp(argv[1], L"control") != 0) return 2;
    const wchar_t *actor = active ? L"C:\\lab\\study-probes\\DailyMarker.exe"
                                  : L"C:\\lab\\study-probes\\RetainedMarker.exe";
    return _wspawnl(_P_WAIT, actor, actor, (const wchar_t *)0) == 0 ? 0 : 1;
}
