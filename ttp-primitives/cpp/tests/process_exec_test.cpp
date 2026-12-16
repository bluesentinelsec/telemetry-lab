#include <catch2/catch_test_macros.hpp>

#include "primitive_runner.hpp"

#ifdef _WIN32
#include <process.h>
#endif

TEST_CASE("process_exec exits zero", "[process_exec]") {
#ifdef _WIN32
    REQUIRE(_spawnl(_P_WAIT, PROCESS_EXEC_BIN, PROCESS_EXEC_BIN, "\"" EMPTY_BIN "\"", nullptr) == 0);
    REQUIRE(_spawnl(_P_WAIT, PROCESS_EXEC_BIN, PROCESS_EXEC_BIN, nullptr) == 1);
#else
    REQUIRE(telemetry_lab::run_primitive(PROCESS_EXEC_BIN) == 0);
#endif
}
