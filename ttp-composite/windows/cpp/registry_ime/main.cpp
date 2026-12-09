/*
 * TTP composite: registry_ime
 *
 * Rule under test
 *   Name:     Suspicious Path In Keyboard Layout IME File Registry Value
 *   Rule ID:  bba5b2da-b87f-bf9d-400f-4250ea169e31
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 13 where TargetObject contains both
 *             \Control\Keyboard Layouts\ and Ime File, and Details contains a
 *             suspicious path fragment such as :\Users\Public\,
 *             :\Windows\Temp\ or \AppData\Roaming\.
 *
 * Behavior
 *   1. Set a REG_SZ value named "Ime File" to
 *      C:\Users\Public\TelemetryFixture.txt under the HKCU key supplied by the
 *      harness, then read it back.
 *
 * Remarks
 *   The harness creates a private HKCU key ending in \Control\Keyboard
 *   Layouts\Fixture and supplies it with the value name Ime File; the written
 *   path string is inert.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"registry_ime", L"string");
}
