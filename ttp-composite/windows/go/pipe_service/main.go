// PsExec Default Named Pipe (0c8c3136-fdc8-792c-0323-898d9ad7ea40)
package main

import "telemetry-lab/windows-composites/internal/native"

func main() { native.Run("pipe_service", "pipe") }
