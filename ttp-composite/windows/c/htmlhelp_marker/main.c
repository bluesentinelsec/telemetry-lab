/*
 * TTP composite: htmlhelp_marker
 *
 * Rule under test
 *   Name:     RedMimicry Winnti Playbook Registry Manipulation
 *   Rule ID:  650005cf-5074-ee69-cbdd-29b2cd94c80d
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 12, 13 or 14 (registry) where TargetObject contains
 *             HKLM\SOFTWARE\Microsoft\HTMLHelp\data.
 *
 * Behavior
 *   1. Launch System32\reg.exe with: add
 *      HKLM\SOFTWARE\Microsoft\HTMLHelp\data-TelemetryLab-<uuid> /v
 *      TelemetryMarker /t REG_SZ /d TelemetryFixture /f.
 *
 * Remarks
 *   The harness creates the HTMLHelp\data-prefixed subkey and passes its path;
 *   the reg.exe child performs the write that Sysmon records.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"htmlhelp_marker", L"help_marker");
}
