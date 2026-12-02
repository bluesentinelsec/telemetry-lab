// Potentially Suspicious Mofcomp Execution (556448b9-4aa4-64bc-02b1-406fcb3f27e0)
package main

import "telemetry-lab/windows-composites/internal/native"

func main() { native.Run("mof_syntax", "mof") }
