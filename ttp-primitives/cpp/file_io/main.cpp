/*
 * TTP primitive: file_io
 *
 *   Write a temporary file and read it back, exercising the file-I/O telemetry
 *   family.
 *
 * Behavior
 *   1. Create a file in the system temporary directory.
 *   2. Write the 14 bytes "telemetry-lab\n" to it and close it.
 *   3. Reopen the file and read the contents back.
 *   4. Delete the file.
 *
 * Remarks
 *   The primitive creates its own file, so it takes no arguments and depends
 *   on no existing state. Uses the fixed name ttp_file_io.dat under
 *   std::filesystem::temp_directory_path(), writes with std::ofstream
 *   (truncating), reopens with std::ifstream, and deletes with
 *   std::filesystem::remove. <fstream> and <filesystem> link the C++ standard
 *   library naturally, so no explicit anchor is needed.
 */

#include <filesystem>
#include <fstream>
#include <string>

int main() {
    std::error_code ec;
    const auto dir = std::filesystem::temp_directory_path(ec);
    if (ec) {
        return 1;
    }
    const auto path = dir / "ttp_file_io.dat";

    {
        std::ofstream out(path, std::ios::binary | std::ios::trunc);
        if (!out) {
            return 1;
        }
        out << "telemetry-lab\n";
    }
    {
        std::ifstream in(path, std::ios::binary);
        if (!in) {
            return 1;
        }
        const std::string content((std::istreambuf_iterator<char>(in)),
                                  std::istreambuf_iterator<char>());
        if (content != "telemetry-lab\n") {
            return 1;
        }
    }

    return std::filesystem::remove(path, ec) ? 0 : 1;
}
