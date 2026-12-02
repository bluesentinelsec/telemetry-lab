// Goofy Guineapig Backdoor IOC (92eb9d11-401e-4a2c-9cf9-3caab548c9ba)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"update_filename", L"copy");
}
