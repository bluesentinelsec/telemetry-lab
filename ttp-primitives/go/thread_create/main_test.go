//go:build linux || windows

package main

import (
	"runtime"
	"testing"
	"time"

	"github.com/michaellong/telemetry-lab/ttp-primitives/go/internal/primitivetest"
)

func TestThreadCreateExitsZero(t *testing.T) {
	primitivetest.ExitsZero(t)
}

func TestWaitForWorker(t *testing.T) {
	started := make(chan struct{})
	release := make(chan struct{})
	done := make(chan struct{})
	go func() {
		runWorker(func() {
			close(started)
			<-release
			// Only the worker should exit. An inline callback would
			// terminate the caller too, so done would never close.
			runtime.Goexit()
		})
		close(done)
	}()
	select {
	case <-started:
	case <-time.After(5 * time.Second):
		t.Fatal("worker never started")
	}
	select {
	case <-done:
		t.Fatal("returned before worker finished")
	case <-time.After(50 * time.Millisecond):
	}
	close(release)
	select {
	case <-done:
	case <-time.After(5 * time.Second):
		t.Fatal("worker did not join")
	}
}
