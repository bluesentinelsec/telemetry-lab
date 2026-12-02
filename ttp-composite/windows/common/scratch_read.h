#pragma once
#include <windows.h>
#include <malloc.h>
#include <stdio.h>
#include <string.h>

static int compare_scratch_sector(int active) {
    const wchar_t *reference = L"C:\\Program Files\\TelemetryLabReadProbe\\reference.bin";
    unsigned char expected[4096];
    FILE *input = _wfopen(reference, L"rb");
    if (!input) return 1;
    size_t size = fread(expected, 1, sizeof(expected), input);
    fclose(input);
    if (size != sizeof(expected)) return 1;
    HANDLE file = CreateFileW(active ? L"\\\\.\\TelemetryLabReadProbe" : reference,
                              GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL,
                              OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return 1;
    void *sector = _aligned_malloc(sizeof(expected), 4096);
    DWORD read = 0;
    int matched = sector && ReadFile(file, sector, sizeof(expected), &read, NULL)
        && read == sizeof(expected) && memcmp(sector, expected, sizeof(expected)) == 0;
    _aligned_free(sector);
    CloseHandle(file);
    if (matched) puts("matched");
    return matched ? 0 : 1;
}
