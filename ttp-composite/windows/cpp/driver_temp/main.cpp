/*
 * TTP composite: driver_temp
 *
 * Rule under test
 *   Name:     Driver Load From A Temporary Directory
 *   Rule ID:  6e113a88-e5eb-817d-0a60-60378ae464b9
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 6 (driver load) where ImageLoaded contains a \Temp\
 *             path component.
 *
 * Behavior
 *   1. Connect to the service control manager, open the kernel service
 *      TelemetryLabDriver93 and start it, causing Windows to load its driver
 *      image.
 *
 * Remarks
 *   The harness stages a copy of the signed inbox Beep driver under a path
 *   containing a \Temp\ component and registers the kernel service; the
 *   program only starts it. The service name and image path are not inputs to
 *   the measured program.
 */

#include "../../common/fixed_driver.h"
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "driver_temp\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    return start_fixture_driver();
}
