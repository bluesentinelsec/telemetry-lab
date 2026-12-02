// Set Suspicious Files as System Files Using Attrib.EXE (9aebfa0b-7720-db4a-6320-6eee3a652c3d)
package main

import "telemetry-lab/windows-composites/internal/native"

func main() { native.Run("system_attribute", "attribute") }
