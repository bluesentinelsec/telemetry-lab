// TTP composite: namespace_unshare_denied
//
// Rule under test
//   Name:     Change namespace privileges via unshare
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: An unshare syscall by a process inside a container whose
//             permitted capabilities do not include CAP_SYS_ADMIN.
//
// Behavior
//   1. Call unshare with CLONE_NEWNET.
//
// Remarks
//   The unshare call is expected to fail with EPERM; the rule matches the
//   unshare syscall event itself, not a successful namespace change.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"golang.org/x/sys/unix"
	"os"
	"runtime"
	"syscall"
)

func main() {
	if !fixture.Begin("namespace_unshare_denied") {
		return
	}
	runtime.LockOSThread()
	defer runtime.UnlockOSThread()
	before, err := os.Stat("/proc/thread-self/ns/net")
	fixture.Must(err)
	fixture.Check(unix.Unshare(unix.CLONE_NEWNET) == unix.EPERM, "expected unprivileged namespace denial")
	after, err := os.Stat("/proc/thread-self/ns/net")
	fixture.Must(err)
	fixture.Check(after.Sys().(*syscall.Stat_t).Ino == before.Sys().(*syscall.Stat_t).Ino, "namespace changed despite denial")
	fmt.Printf("CASE_OK namespace_unshare_denied\n")
}
