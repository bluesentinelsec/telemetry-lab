/*
 * TTP composite: mof_syntax
 *
 * Rule under test
 *   Name:     Potentially Suspicious Mofcomp Execution
 *   Rule ID:  556448b9-4aa4-64bc-02b1-406fcb3f27e0
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) where the image ends in
 *             \mofcomp.exe (or OriginalFileName is mofcomp.exe) and either the
 *             parent is a shell such as cmd.exe or powershell.exe, or the
 *             command line references a user or temp directory such as
 *             \WINDOWS\Temp\; parents WmiPrvSE.exe and InstallUtil.exe are
 *             excluded.
 *
 * Behavior
 *   1. Start C:\Windows\System32\wbem\mofcomp.exe with the command line
 *      mofcomp.exe -check "<path>", where the path is a .mof file under
 *      C:\Windows\Temp.
 *   2. Wait for the compiler and treat a successful parse as success.
 *
 * Remarks
 *   The harness creates a temporary directory under C:\Windows\Temp, writes a
 *   fixture.mof class declaration there, and passes that path; -check only
 *   syntax-checks the file, so WMI is left unchanged.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"mof_syntax", L"mof");
}
