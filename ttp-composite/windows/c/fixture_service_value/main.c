// Changing Existing Service ImagePath Value Via Reg.EXE (8cb0a7eb-beeb-75ce-8f2f-5ca2409b0050)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"fixture_service_value", L"service_marker");
}
