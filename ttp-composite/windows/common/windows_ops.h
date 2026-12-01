/* These operations use Win32 APIs in both the C and C++ builds. */
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <stdio.h>
#include <strsafe.h>
#include <wchar.h>

static int system_operation(const wchar_t *op, const wchar_t *arg, const wchar_t *value) {
    if (wcscmp(op, L"calendar") == 0) {
        HANDLE file = CreateFileW(L"calendar-fixture.txt", FILE_WRITE_ATTRIBUTES, 0, NULL,
                                  CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
        if (file == INVALID_HANDLE_VALUE) return 1;
        SYSTEMTIME date = {0};
        date.wYear = 2031;
        date.wMonth = 1;
        date.wDay = 1;
        FILETIME created;
        BOOL assigned = SystemTimeToFileTime(&date, &created) && SetFileTime(file, &created, NULL, NULL);
        BOOL closed = CloseHandle(file);
        return !assigned || !closed;
    }
    if (wcscmp(op, L"dns") == 0) {
        WSADATA data;
        if (WSAStartup(MAKEWORD(2, 2), &data)) return 1;
        ADDRINFOW hints = {}, *addresses = NULL;
        hints.ai_family = AF_INET;
        int rc = GetAddrInfoW(arg, NULL, &hints, &addresses);
        if (rc == 0 && addresses) {
            WCHAR ip[INET_ADDRSTRLEN];
            const SOCKADDR_IN *addr = (const SOCKADDR_IN *)addresses->ai_addr;
            if (InetNtopW(AF_INET, (void *)&addr->sin_addr, ip, INET_ADDRSTRLEN)) wprintf(L"%ls\n", ip);
            else rc = 1;
            FreeAddrInfoW(addresses);
        }
        WSACleanup();
        return rc != 0;
    }
    if (wcscmp(op, L"library") == 0) {
        HMODULE module = LoadLibraryExW(L"vss_ps.dll", NULL, LOAD_LIBRARY_SEARCH_SYSTEM32);
        if (!module) return 1;
        WCHAR path[MAX_PATH];
        DWORD n = GetModuleFileNameW(module, path, MAX_PATH);
        if (n && n < MAX_PATH) wprintf(L"%ls\n", path);
        return !FreeLibrary(module) || !n || n >= MAX_PATH;
    }
    if (wcscmp(op, L"pipe") == 0) {
        HANDLE pipe = CreateNamedPipeW(arg, PIPE_ACCESS_OUTBOUND | FILE_FLAG_FIRST_PIPE_INSTANCE,
            PIPE_TYPE_BYTE | PIPE_REJECT_REMOTE_CLIENTS, 1, 256, 256, 1000, NULL);
        if (pipe == INVALID_HANDLE_VALUE) return 1;
        FILE *ready = _wfopen(L"ready", L"wb");
        if (!ready || fclose(ready) != 0) { CloseHandle(pipe); return 1; }
        BOOL connected = ConnectNamedPipe(pipe, NULL) || GetLastError() == ERROR_PIPE_CONNECTED;
        DWORD bytes = (DWORD)(wcslen(value) * sizeof(WCHAR)), sent = 0;
        BOOL ok = connected && WriteFile(pipe, value, bytes, &sent, NULL) && sent == bytes && FlushFileBuffers(pipe);
        CloseHandle(pipe);
        return !ok;
    }
    if (wcscmp(op, L"dword") == 0 || wcscmp(op, L"string") == 0) {
        HKEY key;
        if (RegOpenKeyExW(HKEY_CURRENT_USER, arg, 0, KEY_SET_VALUE, &key) != ERROR_SUCCESS) return 1;
        const WCHAR *text = L"C:\\Users\\Public\\TelemetryFixture.txt";
        DWORD one = 1;
        LSTATUS rc = wcscmp(op, L"dword") == 0
            ? RegSetValueExW(key, value, 0, REG_DWORD, (const BYTE *)&one, sizeof(one))
            : RegSetValueExW(key, value, 0, REG_SZ, (const BYTE *)text, (DWORD)((wcslen(text)+1)*sizeof(WCHAR)));
        RegCloseKey(key);
        return rc != ERROR_SUCCESS;
    }
    return 2;
}

/* Only the two fixed, read-only child actions have launch contracts. */
static int launch_fixture(const wchar_t *op, const wchar_t *source) {
    WCHAR directory[MAX_PATH], image[MAX_PATH], command[2048];
    if (!GetSystemDirectoryW(directory, MAX_PATH)) return 1;
    HRESULT result;
    if (wcscmp(op, L"identity") == 0) {
        result = StringCchPrintfW(image, MAX_PATH, L"%ls\\cmd.exe", directory);
        StringCchCopyW(command, 2048, L"cmd.exe /C whoami");
    } else {
        if (wcschr(source, L'"') != NULL) return 1;
        result = StringCchPrintfW(image, MAX_PATH, L"%ls\\wbem\\mofcomp.exe", directory);
        if (FAILED(StringCchPrintfW(command, 2048, L"mofcomp.exe -check \"%ls\"", source))) return 1;
    }
    if (FAILED(result)) return 1;
    STARTUPINFOW start;
    PROCESS_INFORMATION child;
    ZeroMemory(&start, sizeof start);
    ZeroMemory(&child, sizeof child);
    start.cb = sizeof start;
    start.dwFlags = STARTF_USESTDHANDLES;
    start.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    start.hStdOutput = GetStdHandle(STD_OUTPUT_HANDLE);
    start.hStdError = GetStdHandle(STD_ERROR_HANDLE);
    if (!CreateProcessW(image, command, NULL, NULL, TRUE, 0, NULL, NULL, &start, &child)) return 1;
    CloseHandle(child.hThread);
    DWORD code = 1;
    if (WaitForSingleObject(child.hProcess, 10000) == WAIT_OBJECT_0) GetExitCodeProcess(child.hProcess, &code);
    else { TerminateProcess(child.hProcess, 1); WaitForSingleObject(child.hProcess, 1000); }
    CloseHandle(child.hProcess);
    return code != 0;
}
