# Linux Falco coverage: standalone C, C++, Go, and Rust composites

Eighty-nine standalone programs per language target 89 of the **95** supplied syscall rules in
upstream snapshot `e822409d8a2a28c9719f56ace66e8cadebfd2bc3`. Seventy-six targets are among the 81 stock-enabled rules; thirteen are enabled by the
explicit evaluation profile, giving 94 enabled rules. Coverage is 89/95 (93.7%)
of all supplied rules, or 89/94 (94.7%) of the evaluation profile. The supplied collections contain 25 stable,
31 incubating, and 39 sandbox rules. `manifest.json` maps each case to its own
executable and exact target rule; `rule-inventory.csv` preserves selection and
exclusion rationale for all 95 rules.

The latest 25 additions and qualification are tracked in [Linux 67-rule coverage](../../../docs/linux67-coverage/README.md). Earlier twelve-rule additions are tracked in [coverage expansion](../../../docs/coverage-expansion/README.md). The validation sections below retain the historical 30-case qualification evidence.

## Scope: a census of the ruleset

Every one of the 95 rules was reviewed (2026-12-05). A rule is implemented when the test
program can meet its intent itself, with lab configuration where the rule presumes site
configuration (see [lab-configuration.yaml](lab-configuration.yaml)). The six rules not
implemented are excluded deliberately, for one of three reasons:

| Reason | Rules |
| --- | --- |
| **Direct system call only.** No standard-library or OS-native API exists, so every toolchain would issue the same call and the runtime could not vary the telemetry. | BPF Program Not Profiled; Unprivileged Delegation of Page Faults Handling to a Userspace Process |
| **Execution context.** The rule requires a process outside any container, which conflicts with the unit of execution: a fresh container per run for clean state, isolation and attribution. Each keys on a fixed utility's name and arguments, which do not vary with the launching runtime. Two have container counterparts that are measured: Launch Suspicious Network Tool in Container and Netcat Remote Code Execution in Container. | User mgmt binaries; Launch Suspicious Network Tool on Host; Netcat/Socat Remote Code Execution on Host |
| **Hardware.** The lab has no GPU; a fabricated device node would not meet the intent. | Container Accessing GPU Device |

`rule-inventory.csv` records the reason for each; `test_enablement.py` requires the
inventory to match the pinned ruleset exactly and every exclusion to state its reason.

The [shared behavior contract](behavior-contract.md) fixes each case's operation,
inputs, and required outcome for subsequent language ports.

## API policy

Each composite performs its behavior through the language standard library, or through the
OS-native API (libc/POSIX, Go `x/sys/unix`, the Rust `libc` crate) where the standard library
has no equivalent. Composites never issue a system call by number and use no third-party
libraries. A behavior reachable only by a direct system call is out of scope: every toolchain
would issue the same call, so the runtime could not change the emitted telemetry. For this
reason "BPF Program Not Profiled" and "Unprivileged Delegation of Page Faults Handling to a
Userspace Process" were removed on 2026-12-05. `test_source_layout.py` rejects direct system
calls in every Linux and Windows composite.

A runtime's own standard-library mechanism can meet a rule's intent at the source level yet
emit different system calls. For example, Go's `os/exec` relays a `net.Conn` through pipes
instead of duplicating the socket onto standard streams, so the Go `reverse_shell` does not
match the `dup`-based rule. Such misses are measured outcomes and are kept.

## Standalone program contract

Each case has a separate `<case>/main.c` or `main.cpp` or `main.go`, build target, executable,
and hash. It runs its one behavior with no case-selection argument. There is
no `falco_cases` dispatcher, copied dispatcher, or shell wrapper. C (glibc/musl), C++ (libstdc++/libc++), Go (cgo/static), and Rust (static GNU/musl) builds install the programs under `<configuration>/coverage/` as a stable artifact format for the experiment harness. Superseded pilots are removed.

Shared headers provide support functions. The three executable-loading cases
use one fixed benign helper to verify execution; the reverse-shell case uses
one fixed shell. These helpers do not select among test cases. Fixture setup
is a separate `fixture_prepare` program, outside the measurement window.

Every measured program also accepts `--control`: start the **same executable**
with the **same hash and path**, but skip its sole tested behavior. This is a
negative control, not a selector for another TTP. An additional standalone
`negative` program checks the common startup baseline. Active executions must
verify behavior; scoring records whether their exact target rule matches. A valid
miss remains a measured outcome. Controls are expected not to match any
of the 89 selected rules.

`verify_programs.py` checks the actual artifacts: complete roster, ELF format,
unique hashes, correct runtime loader, and absence of other cases' success
markers. For C++, it also checks the selected dynamic standard library and actual imported
library symbols. CI runs these checks for all eight implemented configurations. Release tests preserve every
program under its binary staging subdirectory and reject missing case programs. The broader primitive/composite audit is tracked in
[issue #55](https://github.com/bluesentinelsec/telemetry-lab/issues/55).

## C++ implementation and comparison

Clang++ and C++17 are held constant; the standard library varies between
libstdc++ and libc++. Both configurations use glibc. File streams perform
reads, writes, and truncation; `std::filesystem` performs links, rename,
directory creation, permission changes, and state checks. Streams retain their
default buffering. Paths, payloads, and success criteria match the C suite.
A fixed umask of 0077 gives new stream-created files/directories the same
0600/0700 permissions as the C fixtures.

C++17 has no standard socket, ptrace, fork/exec, or memfd API. Those behaviors
use native Linux/POSIX calls; helper-source reads use `std::ifstream`. Both
runtime builds use identical source. The fixed static C helper and shell are
shared across configurations. Every C++ executable uses the selected library
for control/success output; this does not imply every tested operation goes
through a C++ abstraction. The source documents which API is exercised, and
library internals may legitimately emit different syscalls. Linking alone is
not evidence that a particular behavior will produce a runtime difference.

## Go implementation and comparison

Each selected case has its own `<case>/main.go` package and binary.
The same Go compiler builds it with `CGO_ENABLED=1` and `CGO_ENABLED=0`.
As with the existing primitives, an explicit cgo-tagged linkage anchor ensures
that all cgo programs (including the baseline) really link glibc. No C function
performs the behavior. This axis changes runtime linkage/startup; it does not
imply that Go file or socket operations are delegated to libc. Artifact checks
require matching Go build metadata and dynamic/static ELF properties.

Go file operations use `os`; network operations use `net`; child execution uses
`os/exec`. Paths, payloads, and intended operations follow the shared mapping.
Linux-only socket/ptrace/memfd APIs use pinned `golang.org/x/sys/unix` v0.24.0.
The fixed static helper remains identical across all configurations.

Some implementation mechanisms differ and must be considered when
interpreting telemetry. A reverse shell uses `net.Conn` for standard streams,
so `os/exec` supplies pipes and copy goroutines. Command exchange and completion
are checked, but the unchanged socket-duplication rule may miss that execution.
Go also supports passing socket descriptors directly; this port deliberately
retains the existing Go pilot's pipe-relay approach. A resulting C/Go difference
is not evidence that cgo itself changes alert outcomes.
Memfd execution uses `ExtraFiles` and `/proc/self/fd/3` because Go has no standard
`fexecve` API. Ptrace operations lock the goroutine to its OS thread: attach
uses a disposable `/bin/sleep` child; TRACEME uses Go's pre-exec ptrace option and
the fixed helper. C uses fork-only children for those tracing cases. These are
explicit language implementation choices, not evidence of runtime causation by
themselves. Both Go configurations use identical source and child fixtures.

A valid miss is preserved. The runner still requires all selected targets to
be demonstrated somewhere in the selected run; include the C reference rather
than changing a Go implementation or target rule just to make that gate pass.

## Rust implementation and comparison

Each selected case has its own `<case>/main.rs` and Cargo binary target.
Rust 1.98.1 and the same source are held constant across
`x86_64-unknown-linux-gnu` and `x86_64-unknown-linux-musl`; both use static CRT
linking, following the existing Rust matrix. The pinned `libc` crate (0.2.177)
provides bindings for native APIs; it is not the linked C runtime itself.
GNU links the build host's static glibc; musl links the target toolchain's
bundled static musl. Their target-specific Rust standard libraries also differ,
so this compares target/runtime configurations rather than isolating libc alone.
The compiler, target libraries, and executable hashes must be frozen for the
final experiment. Artifact verification requires static ELF properties, a
compile-target marker, and actual GNU/musl startup symbols, not just filenames.

File behavior uses `std::fs`, `OpenOptions`, and Unix permission/link extensions.
Networking uses `std::net`; child execution uses `std::process::Command`.
The reverse shell retains the existing Rust pilot's direct `TcpStream` to
`OwnedFd` to `Stdio` conversions, with the same shell command and checked reply
as C/C++/Go. Rust's memfd case uses a native memfd plus `Command` execution
through `/proc/self/fd/`, because std has no `fexecve` interface. The memfd is
kept open across exec and the exact fixed helper output is checked.

The packet socket and ptrace cases use explicit native APIs through `libc`.
Ptrace uses fork-only disposable children, matching the C fixtures. No Rust
threads are started in those binaries before fork, and the child uses only
native calls before `_exit` or its pause loop. This avoids disguising a child
exec/startup difference as a ptrace/runtime effect. Both Rust configurations
use identical behavior, paths, payloads, helper, and independent checks.
Standard-library bookkeeping and verification may still emit different events;
valid misses and additional rule matches remain research data.

## Requirements and containment

Use the project's disposable Debian 13 x86-64 EC2 lab with Docker and Falco.
Rustup must provide the pinned Rust toolchain and both Linux targets; SSM
sessions should set explicit `CARGO_HOME`, `RUSTUP_HOME`, and cargo `PATH`.
The programs require a Docker fixture environment. The runner creates a fresh
container with no external networking for each execution. Metadata-service
and UDP peers are sockets in that container's private network namespace;
no real metadata service, credentials, or external target is contacted.

The fixed configuration adds NET_ADMIN and SYS_PTRACE, retains NET_RAW, uses
an unconfined seccomp profile for the exercised syscalls, and makes the private
/dev/shm mount executable. Only the mount and debugfs cases use privileged containers; their operations
are confined to owned private mount/file-image fixtures. Containers have no host
filesystem mounts. Files are synthetic or confined to the disposable layer;
container removal cleans them up. No persistence fixture is activated.

## Collector health

Falco 0.45.0 uses a [pinned libsinsp parser fix](falco-health-fix/README.md) for partially populated syscall-entry events. Setup builds and tests it on the lab host, preserves the packaged detector, and records the actual running binary and build receipt. Detection rules and strict health checks remain unchanged.

## Deploy and run

For the automated CI-artifact/CDK campaign, use `scripts/coverage-expansion/lab.py`;
see the latest qualification report for preserved inputs and phase commands.
The image build installs the fixed external utilities and application fixtures
automatically. The manual source-build workflow below is also available.

Deploy through the existing infrastructure:

```sh
cd lab-environment
npm ci
npx cdk deploy -c linuxOnly=true -c stackName=FalcoCoverageValidation
```

Stage repository source on the host through S3 and SSM. After cloud-init,
install dependencies and run from the staged repository root:

```sh
sudo apt-get update
sudo apt-get install -y gcc make cmake musl-tools libc6-dev python3-yaml \
  clang libc++-dev libc++abi-dev binutils golang
bash ttp-composite/linux/harness/build.sh /opt/lab/standalone-build
sudo bash ttp-composite/linux/harness/setup-detector.sh
sudo python3 ttp-composite/linux/harness/run.py \
  --output /opt/lab/standalone-results --repetitions 3 --seed 20260921
```

The same image contains all eight C, C++, Go, and Rust configurations. A repetition schedules
**1,432 executions**: 89 active programs and 89 same-binary controls per
configuration, plus eight baselines. Three repetitions schedule 4,296.
To validate just C++ (358 executions per repetition), add
`--config linux-cpp-libstdcxx --config linux-cpp-libcxx`. The selected
configurations are recorded in provenance. For a Go qualification with a C
reference under the same image and host, use `--config linux-c-glibc
--config linux-go-cgo --config linux-go-static` (405 executions per repetition).
For Rust with the same C reference, use `--config linux-c-glibc
--config linux-rust-gnu --config linux-rust-musl` (also 405 executions).
Each block is randomized. `--case ID` restricts a diagnostic run and includes
that case's control; it does not validate the complete selection.

The dedicated detector loads the three preserved rule files and the separate enablement profile, evaluates
all matches, and emits one stdout JSON stream. It leaves rule logic, exceptions,
macros and lists unchanged; only the seven documented enabled flags differ. Restore the normal lab service
when reusing the host:

```sh
sudo systemctl stop falco-coverage.service
sudo systemctl start falco-modern-bpf.service
```

## Evidence and interpretation

A behavior succeeds only after checking outputs, data transfer, file state,
or child completion and printing its exact success marker. Alerts are scoped
to the fresh container and journal window and matched by exact rule name.
The runner rejects failed behavior, detector restarts, counter resets, and
increases in any captured drop counter. Invalid attempts remain in the data.
A healthy, successful behavior with no target alert remains a valid miss.

`qualified_case_configurations` requires both a valid target hit and a valid,
clean same-binary control for each case/runtime pair. A value of 134 documents positive/control evidence for all programs in two
selected configurations (536 if all eight configurations demonstrate positives). It is descriptive, not an inclusion requirement: a valid
miss in another runtime remains research data once the target rule has been
demonstrated. The process exits nonzero if a target has never been demonstrated,
any scheduled attempt is invalid, or any negative control fails. Rechecks
must be retained alongside the original attempts, not silently substituted.

The controls test whether startup of the program alone triggers a selected
rule. They do not prove the rules are independent of paths, process names, or
command lines: such event fields are legitimate predicates in several stock
rules. Inspect rule conditions and the alert's event fields before attributing
a future difference to runtime. These Falco syscall rules do not constitute a
static binary-scanning experiment.

Sixty-seven rules are not sixty-seven independent mechanisms. The two metadata targets
share a behavior, and other rules overlap. Preserve non-target matches as
observations without redefining the declared target coverage.

Output includes every program's hash, image ID, randomized plan, behavior and
control output, exact-rule alerts, journal windows, and collector metrics.
`--functional-only` does not claim detection qualification. Preserve the raw
archive before tearing down the disposable stack.

```sh
python3 -m unittest discover -s ttp-composite/linux/harness -p 'test_*.py' -v
```

C results are under `validation/`; C++ results are under `validation/cpp/`; Go results are under `validation/go/`; Rust results are under `validation/rust/`. Earlier dispatcher-based results are
retained under `validation/dispatcher-pilot/` solely as historical evidence;
they do not validate these replacement executables. Other language ports,
Windows coverage, and paired telemetry-analysis integration remain in
[issue #54](https://github.com/bluesentinelsec/telemetry-lab/issues/54).

## Collector health metrics

The lab reads cumulative health counters through Falco's Prometheus endpoint.
`setup-detector.sh` disables periodic metrics-as-alert and metrics-file output,
leaving Prometheus as the sole metrics reader. In Falco 0.45.0, periodic output
and HTTP scrapes can concurrently reset and sum libpman's shared statistics
buffer, making a cumulative event counter appear to decrease even though the
collector process has not restarted. Strict health checks reject such snapshots.
The correction removes the competing reader; it does not suppress detector
alerts, change rules, ignore drop counters, or relax the health gate.

Native qualification uses repeated serial HTTP scrapes with periodic output
enabled, disabled, re-enabled, and disabled again, followed by complete
composite/legacy preflights and an injected collector-stop recovery check.
Keep those diagnostics separate from the 200-repetition validation dataset.
