/*
 * TTP composite: component_image
 *
 * Rule under test
 *   Name:     Suspicious Renamed Comsvcs DLL Loaded By Rundll32
 *   Rule ID:  97ed33b3-cb57-f6d6-631e-cea1c26564c1
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 7 (image load) where the loading process image ends
 *             with \rundll32.exe and the loaded module's import hash is one of
 *             the listed comsvcs.dll IMPHASH values, while the loaded module
 *             filename does not end with \comsvcs.dll.
 *
 * Behavior
 *   1. Resolve the absolute path of component-image-fixture.dll and map it
 *      with LoadLibraryEx using DONT_RESOLVE_DLL_REFERENCES, so imports are
 *      not resolved and no entry point runs.
 *   2. Print the reported module path and free the library.
 *
 * Remarks
 *   The harness copies the measured program to the name rundll32.exe and
 *   places a byte copy of comsvcs.dll (from System32 or the lab-provisioned
 *   catalog-signed component) at component-image-fixture.dll; the rule matches
 *   only if that copy's import hash is one of the Windows versions the rule
 *   lists.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"component_image", L"component_image");
}
