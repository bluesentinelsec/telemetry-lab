/*
 * TTP composite: fixture_service_value
 *
 * Rule under test
 *   Name:     Changing Existing Service ImagePath Value Via Reg.EXE
 *   Rule ID:  8cb0a7eb-beeb-75ce-8f2f-5ca2409b0050
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) where Image ends with \reg.exe
 *             and the command line contains all of 'add',
 *             SYSTEM\CurrentControlSet\Services\ and ImagePath, together with
 *             a -d/ /d value switch.
 *
 * Behavior
 *   1. Launch System32\reg.exe with: add <key> /v ImagePath /t REG_SZ /d
 *      TelemetryFixture /f, where the key path contains
 *      SYSTEM\CurrentControlSet\Services\.
 *
 * Remarks
 *   The harness creates a private HKCU key tree ending in
 *   Software\TelemetryLab-<uuid>\SYSTEM\CurrentControlSet\Services\Fixture and
 *   passes it; no real service is registered. The reg.exe child is the process
 *   that matches the rule.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"fixture_service_value", L"service_marker");
}
