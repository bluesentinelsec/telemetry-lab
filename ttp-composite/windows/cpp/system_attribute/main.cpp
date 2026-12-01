// Set Suspicious Files as System Files Using Attrib.EXE (9aebfa0b-7720-db4a-6320-6eee3a652c3d)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"system_attribute", L"attribute");
}
