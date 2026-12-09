// TTP composite: system_library
//
// Rule under test
//   Name:     Suspicious Volume Shadow Copy VSS_PS.dll Load
//   Rule ID:  6c8b96f5-59cc-95e3-15cb-985b55ea28a1
//   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//   Fires on: Sysmon Event 7 (image load) where ImageLoaded ends in
//             \vss_ps.dll and the loading process is not one of the
//             allow-listed system binaries nor under Program Files.
//
// Behavior
//   1. Load the system DLL vss_ps.dll from System32 and print the loaded
//      module's full path.

package main

import "telemetry-lab/windows-composites/internal/native"

func main() { native.Run("system_library", "library") }
