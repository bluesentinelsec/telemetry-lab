/*
 * TTP composite: hive_filename
 *
 * Rule under test
 *   Name:     Registry Hive File Staged Outside Standard User Profile Path
 *   Rule ID:  e1d639f3-4c34-c242-084c-e65391d5888a
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 11 (file create) where TargetFilename ends with
 *             \NTUSER.DAT or \UsrClass.dat, excluding the standard profile,
 *             UsrClass and system-config locations.
 *
 * Behavior
 *   1. Copy an inert text fixture to a file named NTUSER.DAT in the
 *      destination directory.
 *
 * Remarks
 *   The harness supplies a non-profile destination directory and the
 *   NTUSER.DAT name, so the created path avoids the rule's standard-profile
 *   filters; the file contains no registry hive data.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"hive_filename", L"copy");
}
