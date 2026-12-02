// Suspicious Scripting in a WMI Consumer (56bbb635-99ed-e718-f300-582130579092)
#include "../../common/log_consumer.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("wmi_log_text");
        return 0;
    }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    return register_log_consumer(argv[2], wcscmp(argv[1], L"active") == 0 ? "WScript.Shell" : "neutral");
}
