// Suspicious Encoded Scripts in a WMI Consumer (18aa5578-4930-e3f7-01d6-49277db69f4f)
#include "../../common/log_consumer.h"
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "wmi_log_encoded\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    return register_log_consumer(argv[2], mode == L"active" ? "VGhpcyBwcm9ncmFtIGNhbm5vdCBiZSBydW4gaW4gRE9TIG1vZGU=" : "neutral");
}
