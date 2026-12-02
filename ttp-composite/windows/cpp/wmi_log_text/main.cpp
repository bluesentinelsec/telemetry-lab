// Suspicious Scripting in a WMI Consumer (56bbb635-99ed-e718-f300-582130579092)
#include "../../common/log_consumer.h"
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "wmi_log_text\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    return register_log_consumer(argv[2], mode == L"active" ? "WScript.Shell" : "neutral");
}
