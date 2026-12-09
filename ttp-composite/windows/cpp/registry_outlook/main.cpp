/*
 * TTP composite: registry_outlook
 *
 * Rule under test
 *   Name:     Outlook Security Settings Updated - Registry
 *   Rule ID:  274d29f4-4665-62d0-12a9-e2bd25d2d7c6
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 13 where TargetObject contains both
 *             \SOFTWARE\Microsoft\Office\ and \Outlook\Security\, and the
 *             writing image is not OUTLOOK.EXE under a Microsoft Office
 *             directory.
 *
 * Behavior
 *   1. Set a REG_SZ value named TelemetryFixture to
 *      C:\Users\Public\TelemetryFixture.txt under the HKCU key supplied by the
 *      harness, then read it back.
 *
 * Remarks
 *   The harness creates a private HKCU key containing
 *   \SOFTWARE\Microsoft\Office\...\Outlook\Security\ and supplies it with the
 *   value name; the written value is inert.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"registry_outlook", L"string");
}
