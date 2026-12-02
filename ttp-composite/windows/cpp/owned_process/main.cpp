// Uncommon Process Access Rights For Target Image (0d9cc92d-3ed8-beeb-dea9-8447f14fc31e)
#include "../../common/owned_process.h"
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "owned_process\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    return inspect_owned_child(mode == L"active");
}
