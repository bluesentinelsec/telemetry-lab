# TTP composite scope

A TTP composite is a standalone program that performs the technique one named
detection rule is written to detect. Every composite exists in C, C++, Go and
Rust, and every program also has a control mode that starts the same binary
without performing the technique.

| Platform | Detector | Rules considered | Composites | Builds |
| --- | --- | ---: | ---: | ---: |
| Linux | Falco, unmodified upstream rules | 95 | 89 | 8 |
| Windows | Sysmon events evaluated by Hayabusa 4.1.0 with its bundled Sigma rules | see the selection record | 56 | 8 |

The two platforms have different rule selections. They are not 145 portable
behaviors, and results are not compared across operating systems.

## Linux

The catalog is [`linux/harness/manifest.json`](linux/harness/manifest.json): one
case per rule, with the rule name, the program and the steps it performs. The
rules come from the Falco rules repository at the commit recorded in the
catalog's `upstream_commit`; the rule files are kept unchanged under
[`linux/harness/rules/`](linux/harness/rules/).

All 95 syscall rules in those files were considered.
[`linux/harness/rule-inventory.csv`](linux/harness/rule-inventory.csv) lists
each one with its decision: 89 are implemented and 6 are excluded, each with the
reason. [`linux/harness/behavior-contract.md`](linux/harness/behavior-contract.md)
describes what each program must do.

## Windows

The catalog is [`windows/harness/selection.json`](windows/harness/selection.json).
The 56 rules were drawn by a documented, seeded procedure; the
[selection record](../docs/windows-rule-selection/) holds the procedure, its
amendments and the per-rule status. In several cases the event the rule matches
comes from a fixture the harness provides (for example a mock application the
program starts); each program's source header says so.

## Builds

| Language | Linux | Windows |
| --- | --- | --- |
| C | glibc / musl | UCRT / MSVCRT |
| C++ | libstdc++ / libc++, both on glibc | libstdc++ / libc++, both on UCRT |
| Go | cgo / static (pure Go) | cgo with UCRT / static (pure Go) |
| Rust | GNU (glibc) / musl | MSVC target with UCRT / GNU target with MSVCRT |

The pair of builds differs in a different way for each language, which limits
causal interpretation:

- **C** changes the C library.
- **C++** changes the C++ standard library and holds the C library constant.
- **Go**'s cgo switch changes linkage and startup; it does not mean every Go
  operation goes through the C library.
- **Rust** on Linux changes the target's standard library and C library
  together. On Windows it changes the C runtime, and the MSVC and GNU targets
  also differ in ABI, linker and support libraries.

Toolchains are the current stable releases, not pinned versions. Each build
records the versions and hashes it used.

## A miss is a result

Composites are written to satisfy the intent of the rule using each language's
standard library and the operating system's native API, in the way that is
idiomatic for the language. They are not adjusted until a rule alerts. One
example: the Go reverse shell attaches the connection to the child process the
way Go programs do (`cmd.Stdin = conn`), which relays through pipes, so no
socket is duplicated onto the standard streams and the Falco rule that matches
that duplication does not alert. That miss is reported as a finding.
