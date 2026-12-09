// TTP composite: module_file
//
// Rule under test
//   Name:     PowerShell Module File Created By Non-PowerShell Process
//   Rule ID:  103362bb-15b7-3bed-7f8c-fd7a15fe31f4
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 11 (file create) where TargetFilename contains
//             \WindowsPowerShell\Modules\ or \PowerShell\7\Modules\, and the
//             creating image is not a PowerShell or msiexec process.
//
// Behavior
//   1. Create the directory tree WindowsPowerShell\Modules\TelemetryFixture
//      and copy an inert PowerShell module file TelemetryFixture.psm1 into it.
//
// Remarks
//   The harness supplies the WindowsPowerShell\Modules\... destination path
//   that makes TargetFilename match; because the writer is the measured
//   program rather than powershell.exe, the rule's PowerShell-process filters
//   do not apply.

package main

import "telemetry-lab/windows-composites/internal/native"

func main() { native.Run("module_file", "copy") }
