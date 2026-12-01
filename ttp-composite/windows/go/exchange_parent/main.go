// WMI Backdoor Exchange Transport Agent (f437101a-c305-4280-4062-c0a4301377c0)
package main

import "telemetry-lab/windows-composites/internal/native"

func main() { native.Run("exchange_parent", "hostname") }
