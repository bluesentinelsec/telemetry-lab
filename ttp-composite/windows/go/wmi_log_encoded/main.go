// Suspicious Encoded Scripts in a WMI Consumer (18aa5578-4930-e3f7-01d6-49277db69f4f)
package main

import (
	"os"
	"telemetry-lab/windows-composites/internal/logconsumer"
)

func main() {
	os.Exit(logconsumer.Run("wmi_log_encoded", "VGhpcyBwcm9ncmFtIGNhbm5vdCBiZSBydW4gaW4gRE9TIG1vZGU="))
}
