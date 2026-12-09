/*
 * TTP composite: support_filename
 *
 * Rule under test
 *   Name:     GoToAssist Temporary Installation Artefact
 *   Rule ID:  d95a89f6-c6bd-bcdc-f4d8-49282a6f31e0
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 11 (file create) where TargetFilename contains
 *             \AppData\Local\Temp\LogMeInInc\GoToAssist Remote Support
 *             Expert\.
 *
 * Behavior
 *   1. Copy inert text into a new file named marker.txt under
 *      AppData\Local\Temp\LogMeInInc\GoToAssist Remote Support Expert\.
 *
 * Remarks
 *   The harness supplies the source and the destination path fragment, rooted
 *   in a temporary working directory.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"support_filename", L"copy");
}
