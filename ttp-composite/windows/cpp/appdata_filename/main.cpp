/*
 * TTP composite: appdata_filename
 *
 * Rule under test
 *   Name:     Suspicious File Creation In Uncommon AppData Folder
 *   Rule ID:  38fe3d3a-d397-ce42-ba3b-df0756a71d38
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 11 (file create) where TargetFilename starts with
 *             C:\Users\, contains \AppData\, and ends with a script or
 *             executable extension such as .ps1, while not sitting directly
 *             under \AppData\Local\, \AppData\LocalLow\ or \AppData\Roaming\.
 *
 * Behavior
 *   1. Copy an inert text fixture to a file named marker.ps1 in the directory
 *      supplied as the destination.
 *
 * Remarks
 *   The harness creates a fresh temporary directory directly under the user
 *   profile's AppData folder and passes it as the destination, so the created
 *   path is C:\Users\<user>\AppData\<random>\marker.ps1, which sits under
 *   \AppData\ but not under the Local, LocalLow or Roaming subfolders the rule
 *   filters out.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"appdata_filename", L"copy");
}
