/*
 * TTP primitive: process_exec
 *
 *   Run a no-op executable directly, without a shell. spawn always creates
 *   a child and on Windows runs a command through the interpreter.
 *
 * Behavior
 *   1. Linux: resolve true on PATH and replace this process image with it.
 *      The PID stays the same and no child is created.
 *   2. Windows: launch the supplied absolute path to the fixed C UCRT empty.exe
 *      as one child and wait for it. Windows creates a new PID.
 *   3. Exit zero on success and nonzero on launch or target failure.
 *
 * Remarks
 *   Uses execlp on Linux and CreateProcessW on Windows.
 */

#include <string>

// Keep the C++ standard library linked as in cpp/empty.
std::string stdlib_anchor;

#ifdef _WIN32
#include <windows.h>

int wmain(int argc, wchar_t **argv) {
    if (argc != 2) return 1;

    STARTUPINFOW startup = {0};
    startup.cb = sizeof(startup);
    PROCESS_INFORMATION child;
    if (!CreateProcessW(argv[1], NULL, NULL, NULL, FALSE, 0, NULL, NULL,
                        &startup, &child)) {
        return 1;
    }
    CloseHandle(child.hThread);
    DWORD code;
    int ok = WaitForSingleObject(child.hProcess, INFINITE) == WAIT_OBJECT_0 &&
             GetExitCodeProcess(child.hProcess, &code) && code == 0;
    CloseHandle(child.hProcess);
    return ok ? 0 : 1;
}
#else
#include <unistd.h>

int main() {
    execlp("true", "true", static_cast<char*>(nullptr));
    return 1;  // only reached if exec failed
}
#endif
