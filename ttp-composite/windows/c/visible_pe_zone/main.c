// Hidden Executable In NTFS Alternate Data Stream (e5cca2eb-74d0-c45b-ec14-3c09f568f8c0)
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && !wcscmp(argv[1], L"--id")) { puts("visible_pe_zone"); return 0; }
    if (argc != 4) return 2;
    if (!wcscmp(argv[1], L"control")) return 0;
    if (wcscmp(argv[1], L"active")) return 2;
    FILE *stream = fopen("carrier.exe:Zone.Identifier", "wb");
    if (!stream) return 1;
    int failed = fputs("[ZoneTransfer]\r\nZoneId=3\r\n", stream) == EOF;
    return fclose(stream) != 0 || failed;
}
