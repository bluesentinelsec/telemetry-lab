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
 *   On Linux, system() starts /bin/sh. On Windows, _wspawnl starts the
 *   shell named by ComSpec directly. Wrapping cmd.exe in system() would
 *   start a second interpreter. The /d flag disables AutoRun commands.
 */

#ifdef _WIN32
#include <process.h>
#endif
#include <stdlib.h>

int main(void) {
#ifdef _WIN32
    const wchar_t *shell = _wgetenv(L"ComSpec");
    if (!shell || !*shell) return 1;
    return _wspawnl(_P_WAIT, shell, shell, L"/d", L"/c", L"exit", L"0",
                    (const wchar_t *)0) != 0;
#else
    return system("true") != 0;
#endif
}
