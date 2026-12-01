// Hidden Executable In NTFS Alternate Data Stream (e5cca2eb-74d0-c45b-ec14-3c09f568f8c0)
#include <fstream>
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") { std::cout << "visible_pe_zone\n"; return 0; }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode == L"control") return 0;
    if (mode != L"active") return 2;
    std::ofstream stream("carrier.exe:Zone.Identifier", std::ios::binary);
    stream << "[ZoneTransfer]\r\nZoneId=3\r\n";
    stream.close();
    return stream ? 0 : 1;
}
