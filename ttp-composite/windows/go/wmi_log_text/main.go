// Suspicious Scripting in a WMI Consumer (56bbb635-99ed-e718-f300-582130579092)
package main

import (
	"os"
	"telemetry-lab/windows-composites/internal/logconsumer"
)

func main() { os.Exit(logconsumer.Run("wmi_log_text", "WScript.Shell")) }
