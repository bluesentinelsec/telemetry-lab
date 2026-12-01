// Communication To Uncommon Destination Ports (77ba2a0c-c77c-84b2-e3f8-3a223ed04686)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"uncommon_port", L"echo8080");
}
