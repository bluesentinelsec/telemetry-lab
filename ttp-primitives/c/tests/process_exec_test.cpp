#include <catch2/catch_test_macros.hpp>

#include "primitive_runner.hpp"

TEST_CASE("process_exec exits zero", "[process_exec]") {
#ifdef _WIN32
    const std::string command = "\"" PROCESS_EXEC_BIN "\" \"" EMPTY_BIN "\"";
    REQUIRE(std::system(command.c_str()) == 0);
    REQUIRE(telemetry_lab::run_primitive(PROCESS_EXEC_BIN) == 1);
#else
    REQUIRE(telemetry_lab::run_primitive(PROCESS_EXEC_BIN) == 0);
#endif
}
