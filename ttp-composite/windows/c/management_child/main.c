// ManageEngine Endpoint Central Dctask64.EXE Potential Abuse (17d0fe9a-8771-ca6b-faff-84778a0ee63c)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    if (argc == 4 && wcscmp(argv[1], L"control") != 0) {
        if (wcscmp(argv[1], L"active") || wcscmp(argv[2], L"invokeexe") ||
            wcscmp(argv[3], L"hostname")) return 2;
        return system_operation(L"hostname", argv[2], argv[3]);
    }
    return run_case(argc, argv, L"management_child", L"hostname");
}
