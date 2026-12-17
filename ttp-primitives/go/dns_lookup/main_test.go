//go:build linux || windows

package main

import (
	"strings"
	"testing"

	"github.com/michaellong/telemetry-lab/ttp-primitives/go/internal/primitivetest"
)

func TestDNSLookupExitsZero(t *testing.T) {
	primitivetest.ExitsZero(t)
}

func TestResolveHost(t *testing.T) {
	if !resolveHost("localhost") {
		t.Error("localhost must resolve")
	}
	if resolveHost(strings.Repeat("a", 256)) {
		t.Error("invalid hostname resolved")
	}
}
