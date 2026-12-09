// TTP composite: executable_create
//
// Rule under test
//   Name:     Container Drift Detected (open+create)
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: A file created inside a container (open/openat/creat with
//             O_CREAT) with execute permission, detected as an open-for-exec
//             create, succeeding.
//
// Behavior
//   1. Create /tmp/lab/executable-new with open(O_CREAT|O_EXCL) and mode 0700.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"os"
)

func main() {
	if !fixture.Begin("executable_create") {
		return
	}
	f, e := os.OpenFile("/tmp/lab/executable-new", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0700)
	fixture.Must(e)
	fixture.Must(f.Close())
	st, e := os.Stat("/tmp/lab/executable-new")
	fixture.Must(e)
	fixture.Check(st.Mode().Perm() == 0700, "mode")
	fmt.Print("CASE_OK executable_create\n")
}
