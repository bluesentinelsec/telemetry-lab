// Execute Files with Msdeploy.exe (8942a0b9-1353-b295-02ed-3660caeae9fe)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    if (argc == 4 && wcscmp(argv[1], L"control") != 0) {
        if (wcscmp(argv[1], L"-verb:sync") || wcscmp(argv[2], L"-source:RunCommand=hostname") ||
            wcscmp(argv[3], L"-dest:runCommand=local-fixture")) return 2;
        return system_operation(L"hostname", argv[2], argv[3]);
    }
    return run_case(argc, argv, L"deployment_child", L"hostname");
}
