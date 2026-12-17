//go:build linux || windows

package main

import (
	"testing"

	"github.com/michaellong/telemetry-lab/ttp-primitives/go/internal/primitivetest"
)

func TestProcessEnumerationExitsZero(t *testing.T) {
	primitivetest.ExitsZero(t)
}

func TestProcessCountIncludesRunnerAndTest(t *testing.T) {
	if n := countProcesses(); n < 2 {
		t.Fatalf("expected at least the runner and test, got %d", n)
	}
}
