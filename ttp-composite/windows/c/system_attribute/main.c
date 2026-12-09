/*
 * TTP composite: system_attribute
 *
 * Rule under test
 *   Name:     Set Suspicious Files as System Files Using Attrib.EXE
 *   Rule ID:  9aebfa0b-7720-db4a-6320-6eee3a652c3d
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 where the image ends in \attrib.exe (or
 *             OriginalFileName is ATTRIB.EXE) and the command line contains '
 *             +s', a path such as \Downloads\, and an extension such as
 *             .bat/.dll/.exe/.hta/.ps1/.vbe/.vbs.
 *
 * Behavior
 *   1. Start C:\Windows\System32\attrib.exe with the command line attrib.exe
 *      +s .\Downloads\fixture.bat, setting the system attribute on
 *      Downloads\fixture.bat in the working directory.
 *
 * Remarks
 *   The harness creates the empty Downloads\fixture.bat fixture and reads back
 *   the system attribute afterward.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"system_attribute", L"attribute");
}
