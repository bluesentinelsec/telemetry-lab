//go:build linux || windows

package main

import (
	"os"
	"path/filepath"
	"testing"

	"github.com/michaellong/telemetry-lab/ttp-primitives/go/internal/primitivetest"
)

func TestDirectoryEnumerationExitsZero(t *testing.T) {
	primitivetest.ExitsZero(t)
}

func TestCountEntries(t *testing.T) {
	dir := t.TempDir()
	if n := countEntries(dir); n != 0 {
		t.Fatalf("empty directory: got %d entries", n)
	}
	if err := os.Mkdir(filepath.Join(dir, "subdir"), 0700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "file"), nil, 0600); err != nil {
		t.Fatal(err)
	}
	if n := countEntries(dir); n != 2 {
		t.Fatalf("file and subdirectory: got %d entries", n)
	}
	if countEntries(filepath.Join(dir, "missing")) >= 0 {
		t.Fatal("missing directory counted as readable")
	}
}
