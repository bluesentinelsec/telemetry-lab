// TTP composite: proc_self_fd_write
//
// Rule under test
//   Name:     Modify Container Entrypoint
//   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//   Fires on: Opening /proc/self/exe or a /proc/self/fd/ path for writing by a
//             process inside a container.
//
// Behavior
//   1. Create /tmp/lab/entrypoint-fixture.
//   2. Reopen it for writing through /proc/self/fd/<n> and write the fixture
//      payload.
//
// Remarks
//   Only a fixture file is modified, not a real container entrypoint.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"io"
	"os"
)

func main() {
	if !fixture.Begin("proc_self_fd_write") {
		return
	}
	// Reopen an open file for writing through /proc/self/fd, the path family used to
	// overwrite a container entrypoint (CVE-2019-5736). Only a fixture file is written.
	file, err := os.Create("/tmp/lab/entrypoint-fixture")
	fixture.Must(err)
	alias, err := os.OpenFile(fmt.Sprintf("/proc/self/fd/%d", file.Fd()), os.O_RDWR, 0)
	fixture.Must(err)
	_, err = io.WriteString(alias, fixture.Payload)
	fixture.Must(err)
	fixture.Must(alias.Close())
	_, err = file.Seek(0, io.SeekStart)
	fixture.Must(err)
	buf := make([]byte, len(fixture.Payload))
	_, err = io.ReadFull(file, buf)
	fixture.Must(err)
	fixture.Must(file.Close())
	fixture.Check(string(buf) == fixture.Payload, "file contents")
	fmt.Print("CASE_OK proc_self_fd_write\n")
}
