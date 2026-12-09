/*
 * TTP composite: driver_name
 *
 * Rule under test
 *   Name:     PUA - System Informer Driver Load
 *   Rule ID:  9cc77576-9e50-d2d5-4b29-ecb2adc0764a
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 6 (driver load) where ImageLoaded ends with
 *             \SystemInformer.sys or the loaded driver's SHA-256 is one of the
 *             listed System Informer hashes.
 *
 * Behavior
 *   1. Connect to the service control manager, open the kernel service
 *      TelemetryLabDriver93 and start it, causing Windows to load its driver
 *      image.
 *
 * Remarks
 *   The harness stages a copy of the signed inbox Beep driver under the
 *   basename SystemInformer.sys and registers the kernel service; the program
 *   only starts the already-registered service. Matching is by the
 *   \SystemInformer.sys filename, since the Beep hash is not in the rule's
 *   list. The service name and image path are not inputs to the measured
 *   program.
 */

#include "../../common/fixed_driver.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("driver_name");
        return 0;
    }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    return start_fixture_driver();
}
