/* Both Windows C-family runtimes launch their own absolute image with a fixed relative marker. */
#include <windows.h>
#include <wchar.h>
#include <process.h>
#define TEAMS_MARKER L"fixture\\Microsoft\\Teams\\Local Storage\\leveldb\\telemetry-marker.txt"

static int launch_marker_reader(void) {
    wchar_t image[32768];
    DWORD len = GetModuleFileNameW(NULL, image, 32768);
    if (!len || len >= 32768) return 1;
    return _wspawnl(_P_WAIT, image, L"teams_storage_marker.exe", L"--read-marker",
                    L"\"" TEAMS_MARKER L"\"", (const wchar_t *)NULL) != 0;
}
