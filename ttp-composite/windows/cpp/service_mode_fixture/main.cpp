// Service Startup Type Change Via Wmic.EXE (22af60d5-e1a2-bc7d-0217-f1b824c64cd4)
#include <array>
#include <fstream>
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") { std::cout << "service_mode_fixture\n"; return 0; }
    if (argc == 4 && std::wstring_view(argv[1]) == L"control") return 0;
    constexpr std::array<std::wstring_view, 6> request = {L"service", L"where", L"Name='TelemetryLabFixture'", L"call", L"ChangeStartMode", L"Manual"};
    if (argc != 7) return 2;
    for (size_t i = 0; i < request.size(); i++) if (request[i] != argv[i + 1]) return 2;
    std::ofstream file("TelemetryLabFixture.start-mode", std::ios::binary);
    file << "Manual\n";
    file.close();
    return file ? 0 : 1;
}
