# Current Windows scope

Windows implementation follows the [amended 56-rule roster](../docs/windows-rule-selection/amendment-01/selected.csv). The [amendment record](../docs/windows-rule-selection/amendment-01/README.md) documents the Dropbox exception and its seeded replacement. Current implementation status is recorded per rule in the [native scope ledger](../docs/windows-rule-selection/native-scope.csv). The Windows counts below describe the historical pre-defense cohort. Linux scope continues to use its documented profile.

# TTP composite scope

The selected composite suites exercise **67 Linux target rules** and **56 Windows target rules**, with C, C++, Go and Rust implementations. These are different platform-specific rule selections, not 123 portable behaviors or 123 independent attack mechanisms. Every case is a standalone program with a same-binary no-behavior control. Superseded pilot implementations have been removed. Shared helpers and the Linux startup baseline live under `internal/` and are not composite test cases.

| Platform | Detector and subject corpus | Implemented candidates per language | Qualified target selection | Runtime configurations |
| --- | --- | ---: | ---: | ---: |
| Linux | Falco 0.45.0; pinned 95-rule syscall corpus, 81 stock-enabled / 88 evaluation-enabled | 67 | 67; Go misses the reverse-shell target | 8 |
| Windows | Sysmon and Hayabusa 4.1.0; 4,987 supplied rules, 2,269 enabled for the Sysmon input | 56 | 56; three active/control repetitions per configuration | 8 |

The Windows `.onion` candidate was removed from the programs and experiment scope after local DNS and hosts-file fixtures failed to satisfy its successful-resolution requirement. The ordinary DNS and TCP fixtures require no external endpoints, authentication or application-protocol libraries.

## Implemented runtime matrix

| Language | Linux configurations | Windows configurations |
| --- | --- | --- |
| C | GCC: glibc / musl | GCC: UCRT / MSVCRT |
| C++ | Clang: libstdc++ / libc++, both on glibc | Clang: libstdc++ / libc++, both on UCRT |
| Go | cgo / pure Go | cgo with UCRT / pure Go |
| Rust | Rust 1.98.1: static GNU/glibc / static musl | Rust 1.98.1: MSVC target with UCRT / GNU target with msvcrt, both CRTs linked dynamically |

The comparison axes differ by language and OS. Windows Rust, like Windows C, changes the C runtime (UCRT or msvcrt.dll) while holding CRT linkage dynamic and the compiler version constant; the MSVC and GNU targets also differ in ABI, linker and support libraries. The GNU build links with the MSYS2 MINGW64 toolchain used for the C msvcrt build. This replaced a static-CRT MSVC build in v0.6.0. Linux Rust changes target-specific standard libraries and libc together. Go's cgo toggle changes linkage/startup and does not imply that all Go operations use libc. These distinctions limit causal interpretation.

The 41 additions (12 Linux and 29 Windows) are documented in [coverage expansion](../docs/coverage-expansion/README.md), with full-corpus audits, exact rule predicates and live qualification evidence. A further 25 Linux additions bring supplied-rule coverage to 67/95 (70.5%); see [Linux 67-rule coverage](../docs/linux67-coverage/README.md). Four further Windows additions bring its selection to 56; see [October Windows qualification](../docs/windows-rule-assessment/validation/README.md). The following paragraphs describe the original qualification; new results are recorded separately.

## Qualification is evidence, not a requirement to force every alert

Linux C, C++ and Rust have positive-alert and clean-control evidence for all 30 selected targets in both configurations. Both Go configurations demonstrate 29: the reverse-shell behavior succeeds but its pipe-relay implementation misses the socket-duplication rule. The C reference demonstrates that target; the Go miss remains a measured outcome. See [Linux scope](linux/harness/README.md), [Go evidence](linux/harness/validation/go/README.md), and [Rust evidence](linux/harness/validation/rust/README.md).

Windows C, C++, Go and Rust demonstrate the same 23 targets with clean controls in all eight configurations. The earlier Rust dynamic/static CRT comparison (replaced in v0.6.0 by the GNU/msvcrt build) produced no target-rule or attributable all-rule alert-count differences in its complete qualification runs; see [Rust evidence](windows/harness/validation/rust/README.md). See [Windows rule selection](windows/harness/README.md) and the per-language validation directories. Attribution failures, sensor metadata discrepancies, unsuccessful behavior and incomplete captures remain visible alongside valid outcomes.

Identical alerts do not imply identical telemetry. Qualification establishes that the fixtures and detection mapping are usable; it does not supply the dissertation's balanced repeated experiment or paired tmon event-volume/composition dataset. Final configuration freeze, orchestration, collector-health policy and confirmatory collection remain [#54](https://github.com/bluesentinelsec/telemetry-lab/issues/54). The broader executable/attribution audit remains [#55](https://github.com/bluesentinelsec/telemetry-lab/issues/55).

This scope covers composites only. Windows Rust primitive coverage is a separate task; release manifests list primitive and composite configurations separately.
