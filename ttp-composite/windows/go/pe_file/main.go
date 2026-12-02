// Sysmon File Executable Creation Detected (637b003b-0264-fc60-1767-d6a688a5e302)
package main

import "telemetry-lab/windows-composites/internal/native"

func main() { native.Run("pe_file", "copy") }
