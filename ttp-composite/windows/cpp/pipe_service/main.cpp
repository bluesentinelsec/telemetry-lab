// PsExec Default Named Pipe (0c8c3136-fdc8-792c-0323-898d9ad7ea40)
#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"pipe_service", L"pipe");
}
