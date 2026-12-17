package main

import "testing"

func TestPIDNames(t *testing.T) {
	for name, want := range map[string]bool{"": false, "123": true, "1a": false, "self": false, "١": false} {
		if allDigits(name) != want {
			t.Errorf("allDigits(%q) should be %t", name, want)
		}
	}
}
