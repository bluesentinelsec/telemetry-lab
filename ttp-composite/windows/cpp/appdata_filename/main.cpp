// Suspicious File Creation In Uncommon AppData Folder (38fe3d3a-d397-ce42-ba3b-df0756a71d38)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"appdata_filename", L"copy");
}
