// Sysmon File Executable Creation Detected (637b003b-0264-fc60-1767-d6a688a5e302)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"pe_file", L"copy");
}
