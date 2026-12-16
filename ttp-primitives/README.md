# Primitive implementation scope

Release builds contain 13 cases on each platform, each across eight configurations. This gives 104 test/configuration combinations per platform. Windows configurations cover C (UCRT/MSVCRT), C++ (libstdc++/libc++ on UCRT), Go (cgo/pure Go) and Rust (MSVC target on dynamic UCRT / GNU target on dynamic msvcrt) -- the same eight configurations as the Windows TTP composites. Windows Rust primitives were added in v0.7.0.

Both platforms build `empty`, `file_io`, `spawn`, `process_exec`, `process_enumeration`, `thread_create`, `directory_enumeration`, `memory_allocate`, `pipe_ipc`, `tcp_client`, `tcp_server`, `dns_lookup`, and `http_client`.

## Process lifecycle and direct execution

`spawn` starts one shell and waits for a successful exit. All four languages
use `/bin/sh -c true` on Linux and `cmd.exe /d /c exit 0` on Windows.
Both commands are shell builtins on the lab hosts. Windows uses the shell
path in `ComSpec` and `/d` disables AutoRun. The expected process tree is
`spawn → sh` or `spawn.exe → cmd.exe`, with no grandchildren.

In v0.10.0, Linux Go and Rust launched `/usr/bin/true` directly, and
Windows C and C++ launched a second `cmd.exe`. Keep those measurements
separate from runs using this common shell workload.

`process_exec` invokes a no-op executable without a shell. Linux replaces
the current image with `true` under the same PID. Windows creates one child
and waits for its exit. Both Windows cases therefore include process creation.
Compare runtime effects within each case and OS. The difference between the
Windows cases also includes the choice of target program.

The Windows runner passes the absolute path of `ttp-primitives/windows-c-ucrt/empty.exe`
as the sole argument to every `process_exec.exe`. Reusing this one release
artifact holds the child's runtime constant. For example, from the bundle root
in PowerShell, run `.\ttp-primitives\windows-go-static\process_exec.exe (Resolve-Path .\ttp-primitives\windows-c-ucrt\empty.exe).Path`.
Earlier campaigns retain their original rosters.

Composite scope is separate: see [TTP composite scope](../ttp-composite/SCOPE.md).

## Source layout

Each case has its own `ttp-primitives/<language>/<case>/` directory, with
`main.c`, `main.cpp`, `main.go`, or `main.rs` directly inside it. These sources
are shared across platforms where supported; platform-specific Go files use
`main_linux.go` and `main_windows.go`. Rust case tests remain in `tests/`.
Shared test utilities live under `testing/` or Go `internal/`.

## Source header

Every entry point begins with a comment block of this shape:

```
TTP primitive: pipe_ipc

  Pass a message through an anonymous pipe, exercising the pipe, read, and
  write telemetry family.

Behavior
  1. Create an anonymous pipe.
  2. Write the 14 bytes "telemetry-lab\n" to the write end.
  3. Read 14 bytes back from the read end in the same process.
  4. Exit 0 if the bytes read equal the bytes written, nonzero otherwise.

Remarks
  ...
```

The purpose and **Behavior** are the same text in the four languages of a
primitive. **Remarks** holds what one implementation does that matters for
reading its telemetry: the API it uses, anything it does differently from the
others, and why a build needs an explicit runtime anchor.
`ttp-composite/linux/harness/test_source_layout.py` checks the shape and that
the shared text is identical.
