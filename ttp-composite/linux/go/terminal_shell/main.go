// Target rule: Terminal shell in container
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"golang.org/x/sys/unix"
	"os"
	"runtime"
	"strings"
	"syscall"
)

// The shell prints the marker as its argument; the binary carries it with its newline.
var marker = "CASE_OK terminal_shell\n"

func main() {
	if !fixture.Begin("terminal_shell") {
		return
	}
	// Acquire a pseudo-terminal as the session's controlling terminal, then become an
	// interactive shell in place, as `docker exec -it CONTAINER sh` does. The standard
	// library has no pseudo-terminal API, so the ptmx ioctls use x/sys/unix wrappers.
	master, err := os.OpenFile("/dev/ptmx", os.O_RDWR|syscall.O_NOCTTY, 0)
	fixture.Must(err)
	mfd := int(master.Fd())
	fixture.Must(unix.IoctlSetPointerInt(mfd, unix.TIOCSPTLCK, 0))
	number, err := unix.IoctlGetUint32(mfd, unix.TIOCGPTN)
	fixture.Must(err)
	sid, err := unix.Getsid(0)
	fixture.Must(err)
	if sid != os.Getpid() {
		_, err = syscall.Setsid()
		fixture.Must(err)
	}
	tty, err := os.OpenFile(fmt.Sprintf("/dev/pts/%d", number), os.O_RDWR, 0)
	fixture.Must(err)
	fixture.Must(unix.IoctlSetInt(int(tty.Fd()), unix.TIOCSCTTY, 0))
	fixture.Must(syscall.Dup2(int(tty.Fd()), 0))
	fixture.Must(tty.Close())
	// The master stays open across exec: closing it would hang up the shell's terminal.
	// os opens files close-on-exec, so clear the flag on the master descriptor.
	flags, err := unix.FcntlInt(uintptr(mfd), unix.F_GETFD, 0)
	fixture.Must(err)
	_, err = unix.FcntlInt(uintptr(mfd), unix.F_SETFD, flags&^unix.FD_CLOEXEC)
	fixture.Must(err)
	err = syscall.Exec("/bin/sh", []string{"sh", "-c", "printf '%s\\n' \"$1\"", "sh",
		strings.TrimSuffix(marker, "\n")}, os.Environ())
	runtime.KeepAlive(master) // the finalizer must not close the master before exec
	fixture.Must(err)
	panic("exec returned")
}
