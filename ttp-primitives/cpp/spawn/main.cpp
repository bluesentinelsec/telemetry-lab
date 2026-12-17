/*
 * TTP primitive: spawn
 *
 *   Start one shell child and wait for it. process_exec runs an executable
 *   without a shell and on Linux replaces the current image in place.
 *
 * Behavior
 *   1. Launch /bin/sh -c true on Linux or cmd.exe /d /c exit 0 on Windows.
 *      The shell runs a builtin and starts no further processes.
 *   2. Wait for the shell to exit.
 *   3. Return zero only if the shell launched and exited successfully.
 *
 * Remarks
 *   On Linux, std::system() starts /bin/sh. On Windows, _wspawnl starts the
 *   shell named by ComSpec directly. Wrapping cmd.exe in std::system() would
 *   start a second interpreter. The /d flag disables AutoRun commands.
 *   The string anchor keeps the C++ standard library linked.
 */

#ifdef _WIN32
#include <process.h>
#endif
#include <cstdlib>
#include <string>

// Substrate anchor: forces the C++ standard library to be linked. See
// empty/main.cpp for the full rationale.
std::string stdlib_anchor;

int main() {
#ifdef _WIN32
    const wchar_t *shell = _wgetenv(L"ComSpec");
    if (!shell || !*shell) return 1;
    return _wspawnl(_P_WAIT, shell, shell, L"/d", L"/c", L"exit", L"0",
                    static_cast<const wchar_t *>(nullptr)) != 0;
#else
    return std::system("true") != 0;
#endif
}
