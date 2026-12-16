package main

import (
	"os/exec"
	"path/filepath"
	"testing"
)

func TestDirectExecution(t *testing.T) {
	dir := t.TempDir()
	launcher := filepath.Join(dir, "process_exec.exe")
	target := filepath.Join(dir, "test empty.exe")
	for path, pkg := range map[string]string{launcher: ".", target: "../empty"} {
		if out, err := exec.Command("go", "build", "-o", path, pkg).CombinedOutput(); err != nil {
			t.Fatalf("build %s: %v\n%s", pkg, err, out)
		}
	}
	if err := exec.Command(launcher, target).Run(); err != nil {
		t.Fatal(err)
	}
	if err := exec.Command(launcher, target+".missing").Run(); err == nil {
		t.Fatal("missing target reported success")
	}
}
