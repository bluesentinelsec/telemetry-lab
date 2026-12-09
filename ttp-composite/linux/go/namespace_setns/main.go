// TTP composite: namespace_setns
//
// Rule under test
//   Name:     Change thread namespace
//   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//   Fires on: A setns syscall by a named process (changing its namespace),
//             outside the known container-runtime and orchestration tools.
//
// Behavior
//   1. Open the prepared network-namespace file /tmp/lab/netns.
//   2. Call setns on that descriptor with CLONE_NEWNET to join the namespace.
//
// Remarks
//   Depends on a namespace file bind-mounted at /tmp/lab/netns and on
//   CAP_SYS_ADMIN, both provided by the harness for this case.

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
	if !fixture.Begin("namespace_setns") {
		return
	}
	runtime.LockOSThread()
	defer runtime.UnlockOSThread()
	before, err := os.Stat("/proc/thread-self/ns/net")
	fixture.Must(err)
	fd, err := unix.Open("/tmp/lab/netns", unix.O_RDONLY, 0)
	fixture.Must(err)
	defer unix.Close(fd)
	var target unix.Stat_t
	fixture.Must(unix.Fstat(fd, &target))
	fixture.Check(before.Sys().(*syscall.Stat_t).Ino != target.Ino, "namespace already joined")
	fixture.Must(unix.Setns(fd, unix.CLONE_NEWNET))
	after, err := os.Stat("/proc/thread-self/ns/net")
	fixture.Must(err)
	fixture.Check(after.Sys().(*syscall.Stat_t).Ino != before.Sys().(*syscall.Stat_t).Ino, "namespace unchanged")
	fmt.Printf("CASE_OK namespace_setns\n")
}
