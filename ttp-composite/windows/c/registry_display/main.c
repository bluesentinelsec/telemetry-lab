/*
 * TTP composite: registry_display
 *
 * Rule under test
 *   Name:     Registry Hide Function from User
 *   Rule ID:  ce6bf61e-b708-a6e9-b5e9-ca5cfad5a396
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 13 (registry value set) where TargetObject ends in
 *             one of the CurrentVersion\Policies\Explorer\HideClock/HideSCA*
 *             values with Details DWORD (0x00000001), or the
 *             Explorer\Advanced\ShowInfoTip/ShowCompColor values with DWORD
 *             (0x00000000).
 *
 * Behavior
 *   1. Set a REG_DWORD value named HideClock to 1 under the HKCU key supplied
 *      by the harness, then read it back.
 *
 * Remarks
 *   The harness creates a private HKCU key whose suffix ends in
 *   ...\CurrentVersion\Policies\Explorer and supplies that key path plus the
 *   value name HideClock.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"registry_display", L"dword");
}
