#pragma once
#include <windows.h>

/* The fixture harness registers only the verified inbox image. Neither the
   service name nor its image path is an input to the measured program. */
static int start_fixture_driver(void) {
    SC_HANDLE manager = OpenSCManagerW(NULL, NULL, SC_MANAGER_CONNECT);
    if (!manager) return 1;
    SC_HANDLE driver = OpenServiceW(manager, L"TelemetryLabDriver93", SERVICE_START);
    int result = driver && StartServiceW(driver, 0, NULL) ? 0 : 1;
    if (driver) CloseServiceHandle(driver);
    CloseServiceHandle(manager);
    return result;
}
