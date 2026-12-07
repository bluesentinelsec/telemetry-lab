/* These operations use Win32 APIs in both the C and C++ builds. */
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <stdio.h>
#include <process.h>
#include <strsafe.h>
#include <wchar.h>

/* A single fixed-size exchange on the approved listener's port. */
static int exchange_nonce(const wchar_t *address, const wchar_t *challenge) {
    char expected[24], received[24];
    if (wcslen(challenge) != sizeof expected) return 1;
    for (size_t i = 0; i < sizeof expected; ++i) {
        if (!wcschr(L"0123456789abcdef", challenge[i])) return 1;
        expected[i] = (char)challenge[i];
    }
    WSADATA data;
    if (WSAStartup(MAKEWORD(2, 2), &data)) return 1;
    SOCKET client = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    struct sockaddr_in destination = {0};
    destination.sin_family = AF_INET;
    destination.sin_port = htons(8080);
    int failed = client == INVALID_SOCKET || InetPtonW(AF_INET, address, &destination.sin_addr) != 1
        || connect(client, (struct sockaddr *)&destination, sizeof destination) == SOCKET_ERROR;
    int written = 0, read_count = 0;
    while (!failed && written < 24) {
        int n = send(client, expected + written, 24 - written, 0);
        if (n <= 0) failed = 1; else written += n;
    }
    while (!failed && read_count < 24) {
        int n = recv(client, received + read_count, 24 - read_count, 0);
        if (n <= 0) failed = 1; else read_count += n;
    }
    if (!failed && memcmp(expected, received, sizeof expected) == 0) wprintf(L"%ls\n", challenge);
    else failed = 1;
    if (client != INVALID_SOCKET) closesocket(client);
    WSACleanup();
    return failed;
}

static int fixed_child(const wchar_t *image, const wchar_t *const *arguments) {
    wchar_t directory[MAX_PATH], path[MAX_PATH];
    if (!GetSystemDirectoryW(directory, MAX_PATH)) return 1;
    if (FAILED(StringCchPrintfW(path, MAX_PATH, L"%ls\\%ls", directory, image))) return 1;
    return _wspawnv(_P_WAIT, path, arguments) != 0;
}

static int system_operation(const wchar_t *op, const wchar_t *arg, const wchar_t *value) {
    if (wcscmp(op, L"hostname") == 0) {
        const wchar_t *arguments[] = {L"hostname.exe", NULL};
        return fixed_child(L"hostname.exe", arguments);
    }
    if (wcscmp(op, L"version") == 0) {
        const wchar_t *arguments[] = {L"cmd.exe", L"/d", L"/c", L"ver", NULL};
        return fixed_child(L"cmd.exe", arguments);
    }
    if (wcscmp(op, L"support_read") == 0) {
        const wchar_t *arguments[] = {L"cmd.exe", L"/d", L"/c", L"type", L".\\Temp\\ScreenConnect\\marker.txt", NULL};
        return fixed_child(L"cmd.exe", arguments);
    }
    if (wcscmp(op, L"marker_read") == 0) {
        const wchar_t *arguments[] = {L"cmd.exe", L"/d", L"/c", L"type", L"gthread-3.6.dll", NULL};
        return fixed_child(L"cmd.exe", arguments);
    }
    if (wcscmp(op, L"attribute") == 0) {
        const wchar_t *arguments[] = {L"attrib.exe", L"+s", L".\\Downloads\\fixture.bat", NULL};
        return fixed_child(L"attrib.exe", arguments);
    }
    if (wcscmp(op, L"service_marker") == 0) {
        const wchar_t *prefix = L"HKCU\\Software\\TelemetryLab-";
        if (wcsncmp(arg, prefix, wcslen(prefix)) != 0) return 2;
        const wchar_t *arguments[] = {L"reg.exe", L"add", arg, L"/v", L"ImagePath", L"/t", L"REG_SZ", L"/d", L"TelemetryFixture", L"/f", NULL};
        return fixed_child(L"reg.exe", arguments);
    }
    if (wcscmp(op, L"classes_marker") == 0) {
        if (wcslen(arg) != 32 || wcsspn(arg, L"0123456789abcdef") != 32) return 2;
        wchar_t key[96];
        if (FAILED(StringCchPrintfW(key, 96, L"HKCR\\ms-msdt\\TelemetryLab-%ls", arg))) return 1;
        const wchar_t *arguments[] = {L"reg.exe", L"add", key, L"/v", L"TelemetryMarker",
                                      L"/t", L"REG_SZ", L"/d", L"TelemetryFixture", L"/f", NULL};
        return fixed_child(L"reg.exe", arguments);
    }
    if (wcscmp(op, L"help_marker") == 0) {
        const wchar_t *prefix = L"HKLM\\SOFTWARE\\Microsoft\\HTMLHelp\\data-TelemetryLab-";
        if (wcsncmp(arg, prefix, wcslen(prefix)) != 0) return 2;
        const wchar_t *arguments[] = {L"reg.exe", L"add", arg, L"/v", L"TelemetryMarker", L"/t", L"REG_SZ", L"/d", L"TelemetryFixture", L"/f", NULL};
        return fixed_child(L"reg.exe", arguments);
    }
    if (wcscmp(op, L"defaultpack") == 0) {
        const wchar_t *parent = L"C:\\lab\\fixtures\\defaultpack-mock\\DefaultPack.exe";
        return _wspawnl(_P_WAIT, parent, L"DefaultPack.exe", (const wchar_t *)NULL) != 0;
    }
    if (wcscmp(op, L"office_echo") == 0) {
        const wchar_t *actor = L"C:\\lab\\fixtures\\excel-mock\\Excel.exe";
        return _wspawnl(_P_WAIT, actor, L"Excel.exe", value, (const wchar_t *)NULL) != 0;
    }
    if (wcscmp(op, L"echo8080") == 0) return exchange_nonce(arg, value);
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
        /* Sysmon names the process of a DNS query when the event is delivered, up to a few
           seconds after the query. A program that has already exited is recorded as
           <unknown process> with a zero ProcessGuid, which cannot be attributed. */
        fflush(stdout);
        Sleep(5000);
        return rc != 0;
    }
    if (wcscmp(op, L"library") == 0 || wcscmp(op, L"image_fixture") == 0 || wcscmp(op, L"component_image") == 0) {
        WCHAR absolute[MAX_PATH];
        const wchar_t *name = L"vss_ps.dll";
        DWORD flags = LOAD_LIBRARY_SEARCH_SYSTEM32;
        if (wcscmp(op, L"library") != 0) {
            const wchar_t *basename = wcscmp(op, L"component_image") == 0 ? L"component-image-fixture.dll" : L"ShellChromeAPI.dll";
            DWORD length = GetFullPathNameW(basename, MAX_PATH, absolute, NULL);
            if (!length || length >= MAX_PATH) return 1;
            name = absolute;
            flags = DONT_RESOLVE_DLL_REFERENCES;
        }
        HMODULE module = LoadLibraryExW(name, NULL, flags);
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
