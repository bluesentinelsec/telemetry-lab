// TTP primitive: thread_create
//
//   Create one worker and wait for it to finish, exercising the
//   thread-lifecycle telemetry path.
//
// Behavior
//   1. Start one worker that does nothing (an operating-system thread in C,
//      C++ and Rust; a goroutine in Go).
//   2. Wait for the worker to finish.
//   3. Exit 0.
//
// Remarks
//   A goroutine is not a one-to-one equivalent of an operating-system thread:
//   the Go runtime multiplexes goroutines onto its own pool of threads, so
//   starting the worker does not necessarily create a new thread, and the
//   thread-creation telemetry can differ from the other three languages. The
//   worker is started with a go statement and awaited with sync.WaitGroup.
//   anchor_cgo.go imports cgo so that the CGO_ENABLED=1 build links the
//   platform C runtime.

//go:build linux || windows

package main

import (
	"sync"
)

func main() {
	runWorker(func() {})
}

func runWorker(work func()) {
	var wg sync.WaitGroup
	wg.Add(1)
	go func() {
		defer wg.Done()
		work()
	}()
	wg.Wait()
}
