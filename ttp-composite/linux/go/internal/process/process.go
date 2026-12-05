package process

import (
	"bytes"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"golang.org/x/sys/unix"
	"io"
	"os"
	"os/exec"
	"runtime"
	"syscall"
)

func ExecuteHelper(path string, memory bool) {
	var f *os.File
	var err error
	if memory {
		fd, e := unix.MemfdCreate("lab-helper", 0)
		fixture.Must(e)
		f = os.NewFile(uintptr(fd), "lab-helper")
	} else {
		f, err = os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, 0700)
		fixture.Must(err)
	}
	src, err := os.Open("/opt/coverage/helper")
	fixture.Must(err)
	_, err = io.Copy(f, src)
	fixture.Must(err)
	fixture.Must(src.Close())
	fixture.Must(f.Chmod(0700))
	var cmd *exec.Cmd
	if memory {
		// Go has no fexecve wrapper. ExtraFiles keeps the memfd at fd 3 in the
		// child; exec through /proc/self/fd/3 still executes the in-memory file.
		defer f.Close()
		cmd = exec.Command("/proc/self/fd/3")
		cmd.Args[0] = "lab-helper"
		cmd.ExtraFiles = []*os.File{f}
	} else {
		fixture.Must(f.Close())
		defer os.Remove(path)
		cmd = exec.Command(path)
	}
	data, err := cmd.Output()
	fixture.Must(err)
	fixture.Check(bytes.Equal(data, []byte("HELPER_OK\n")), "helper completion")
}
func Attach() {
	// Linux ptrace ownership is per OS thread, not per Go goroutine.
	runtime.LockOSThread()
	defer runtime.UnlockOSThread()
	cmd := exec.Command("/bin/sleep", "10")
	fixture.Must(cmd.Start())
	defer cmd.Process.Kill()
	pid := cmd.Process.Pid
	fixture.Must(unix.PtraceAttach(pid))
	// Start may return while the child is still completing exec. An exec
	// SIGTRAP can precede the SIGSTOP requested by ATTACH. Consume the latter
	// before detaching, or its late delivery can leave an untraced stopped child.
	// See ptrace(2), "Attaching and detaching".
	for {
		var status unix.WaitStatus
		got, err := unix.Wait4(pid, &status, 0, nil)
		if err == unix.EINTR {
			continue
		}
		fixture.Must(err)
		fixture.Check(got == pid && status.Stopped(), "child tracing stop")
		sig := status.StopSignal()
		if sig == syscall.SIGSTOP {
			break
		}
		if sig == syscall.SIGTRAP {
			sig = 0
		} // suppress the exec trap
		fixture.Must(unix.PtraceCont(pid, int(sig)))
	}
	fixture.Must(unix.PtraceDetach(pid))
	fixture.Must(cmd.Process.Signal(syscall.SIGTERM))
	err := cmd.Wait()
	fixture.Check(err != nil, "child must terminate by SIGTERM")
	st, ok := cmd.ProcessState.Sys().(syscall.WaitStatus)
	fixture.Check(ok && st.Signaled() && st.Signal() == syscall.SIGTERM, "child termination")
}
func TraceMe() {
	runtime.LockOSThread()
	defer runtime.UnlockOSThread()
	// Go's fork/exec path issues PTRACE_TRACEME in the child before exec.
	// The same benign helper provides a checked child completion.
	cmd := exec.Command("/opt/coverage/helper")
	cmd.SysProcAttr = &syscall.SysProcAttr{Ptrace: true}
	var output bytes.Buffer
	cmd.Stdout = &output
	fixture.Must(cmd.Start())
	defer cmd.Process.Kill()
	var status unix.WaitStatus
	got, err := unix.Wait4(cmd.Process.Pid, &status, 0, nil)
	fixture.Must(err)
	fixture.Check(got == cmd.Process.Pid && status.Stopped() && status.StopSignal() == syscall.SIGTRAP, "traceme exec stop")
	fixture.Must(unix.PtraceDetach(cmd.Process.Pid))
	fixture.Must(cmd.Wait())
	fixture.Check(output.String() == "HELPER_OK\n", "traced child completion")
}

// credential runs a child under one user and group ID with the standard
// library's default credential change, which also clears supplementary groups.
func credential(id int) *syscall.SysProcAttr {
	return &syscall.SysProcAttr{Credential: &syscall.Credential{Uid: uint32(id), Gid: uint32(id)}}
}

// exitStatus returns a reaped child's exit status; termination by a signal fails the case.
func exitStatus(state *os.ProcessState) int {
	status, ok := state.Sys().(syscall.WaitStatus)
	fixture.Check(ok && status.Exited(), "child exit")
	return status.ExitStatus()
}

// Spawn starts the program at path with argv (argv[0] included), optionally under another
// user and group ID (-1 keeps the caller's). stdin is /dev/null, stderr is inherited and
// stdout is captured. os/exec reports a failed exec or credential change from Start through
// its own close-on-exec pipe, so a returned status proves the program image was executed.
func Spawn(path string, argv []string, id int) (string, int) {
	cmd := &exec.Cmd{Path: path, Args: argv, Stderr: os.Stderr}
	if id >= 0 {
		cmd.SysProcAttr = credential(id)
	}
	data, err := cmd.Output()
	if _, exited := err.(*exec.ExitError); !exited {
		fixture.Must(err)
	}
	return string(data), exitStatus(cmd.ProcessState)
}

// SpawnEmptyArgv executes path with an empty argument vector (argc == 0) under the given
// user and group ID. os/exec always supplies argv[0], so this uses os.StartProcess.
// Plumbing and the exec proof match Spawn; the output is drained and discarded.
func SpawnEmptyArgv(path string, id int) int {
	null, err := os.Open(os.DevNull)
	fixture.Must(err)
	r, w, err := os.Pipe()
	fixture.Must(err)
	proc, err := os.StartProcess(path, []string{}, &os.ProcAttr{
		Files: []*os.File{null, w, os.Stderr},
		Sys:   credential(id),
	})
	fixture.Must(err)
	fixture.Must(w.Close())
	fixture.Must(null.Close())
	_, err = io.Copy(io.Discard, r)
	fixture.Must(err)
	fixture.Must(r.Close())
	state, err := proc.Wait()
	fixture.Must(err)
	return exitStatus(state)
}

// RunHelper runs the fixed benign helper (or a runtime-staged copy of it) and requires its output.
func RunHelper(path string, argv []string) {
	out, status := Spawn(path, argv, -1)
	fixture.Check(status == 0, "helper exit status")
	fixture.Check(out == "HELPER_OK\n", "helper completion")
}
