// WMI Backdoor Exchange Transport Agent (f437101a-c305-4280-4062-c0a4301377c0)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"exchange_parent", L"hostname");
}
