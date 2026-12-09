// TTP composite: pe_directive
//
// Rule under test
//   Name:     Potentially Suspicious Self Extraction Directive File Created
//   Rule ID:  f12a81df-f0e4-022e-19bc-611939b04b6b
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 29 (file executable detected) where TargetFilename
//             ends in .sed.
//
// Behavior
//   1. Copy a Windows PE byte-for-byte into a new file named copy.sed in the
//      run directory.
//
// Remarks
//   The harness supplies the source (the system System32\whoami.exe) and the
//   destination path, so the fixture bytes stay constant across language
//   builds; the FileExecutableDetected sensor must be watching the run
//   directory.

package main

import "telemetry-lab/windows-composites/internal/native"

func main() { native.Run("pe_directive", "copy") }
