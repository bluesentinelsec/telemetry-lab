// Suspicious Encoded Scripts in a WMI Consumer (18aa5578-4930-e3f7-01d6-49277db69f4f)
#include "../../common/log_consumer.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("wmi_log_encoded");
        return 0;
    }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    return register_log_consumer(argv[2], wcscmp(argv[1], L"active") == 0 ? "VGhpcyBwcm9ncmFtIGNhbm5vdCBiZSBydW4gaW4gRE9TIG1vZGU=" : "neutral");
}
