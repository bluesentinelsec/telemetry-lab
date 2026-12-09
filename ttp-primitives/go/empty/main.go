// TTP primitive: empty
//
//   Do nothing and exit, exercising only the telemetry produced by process and
//   language-runtime startup and teardown.
//
// Behavior
//   1. Return from main immediately with exit status 0.
//
// Remarks
//   A bare main links no C runtime under either cgo setting, so anchor_cgo.go
//   imports cgo to make the CGO_ENABLED=1 build link the platform C runtime.

package main

// The cgo-linkage concession that makes this primitive a valid discriminator
// for the CGO on/off substrate axis lives in anchor_cgo.go (compiled only when
// cgo is enabled).
func main() {}
