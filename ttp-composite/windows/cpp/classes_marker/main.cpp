/*
 * TTP composite: classes_marker
 *
 * Rule under test
 *   Name:     Suspicious Set Value of MSDT in Registry (CVE-2022-30190)
 *   Rule ID:  73241487-2965-01bb-25d9-7306639a8a3b
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 13 (registry value set) where TargetObject starts
 *             with HKCR\ms-msdt\.
 *
 * Behavior
 *   1. Launch System32\reg.exe with: add HKCR\ms-msdt\TelemetryLab-<32 hex> /v
 *      TelemetryMarker /t REG_SZ /d TelemetryFixture /f.
 *
 * Remarks
 *   The harness creates the backing key under
 *   HKLM\Software\Classes\ms-msdt\TelemetryLab-<token> and supplies the 32-hex
 *   token; the reg.exe child is the writer, and Sysmon records the write
 *   against the HKCR\ms-msdt\ path. No MSDT protocol handler or command is
 *   installed.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"classes_marker", L"classes_marker");
}
