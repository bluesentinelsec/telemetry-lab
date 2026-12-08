# Shared Linux composite behavior contract

Every language implements the same case IDs and exact target rules in
`manifest.json`. A port may change language/library APIs; it must preserve the
operation, fixture inputs, and independently checked outcome below. A valid
no-alert outcome does not authorize changing the rule or substituting another
behavior to obtain an alert. Additional matches are retained separately.

Every case is a standalone program. Its `--control` mode skips only its tested
behavior. Setup completes before capture, and a fresh isolated container is
used for each execution. The payload is exactly `telemetry-lab-fixture\n`.
All networking stays within that container's network namespace. The helper at
`/opt/coverage/helper` is the same static binary for every configuration and
prints `HELPER_OK\n`. No persistence fixture is activated.

| Case | Operation and fixed inputs | Required outcome |
| --- | --- | --- |
| traversal_read | Read `/tmp/lab/../../etc/shadow`, preserving the traversal path | Exact payload read |
| sensitive_read | Read `/etc/shadow` | Exact payload read |
| log_truncate | Open `/var/log/lab.log` for writing with truncation | Existing file becomes empty |
| sensitive_symlink | Link `/tmp/lab/link` to `/etc/shadow` | Target verified; link removed |
| sensitive_hardlink | Link `/etc/shadow` at `/tmp/lab/hard` | Same inode/device verified; link removed |
| packet_socket | Open AF_PACKET/SOCK_RAW with ETH_P_ALL | Socket opens and closes; no capture |
| reverse_shell | Loopback TCP `127.0.0.1:4444`; `/bin/sh` executes `printf 'SHELL_OK\n'; exit` | `SHELL_OK\n` returned over connection; shell exits successfully |
| ptrace_attach | Attach to and detach from own disposable, live child | Trace stop verified; child terminated by SIGTERM and reaped |
| ptrace_traceme | Child requests PTRACE_TRACEME | Request succeeds; child exits successfully and is reaped |
| exec_shm | Copy fixed helper to `/dev/shm/lab-helper` and execute | Exact helper output; successful child completion |
| drop_execute | Copy fixed helper to `/tmp/lab-helper` and execute | Exact helper output; successful child completion |
| memfd_execute | Copy fixed helper into memfd `lab-helper` and execute it | Exact helper output; successful child completion |
| shell_config_write | Write payload to `/root/.bashrc` | Expected file size |
| cron_write | Write payload to `/etc/cron.d/lab_fixture` | Expected file size |
| ssh_read | Read `/root/.ssh/lab_key` | Exact payload read |
| udp_exchange | Connected UDP send to private peer `198.18.0.1:44445` | Peer receives exact payload |
| dev_file | Write payload to `/dev/lab_fixture` | Expected file size |
| metadata_ec2 | TCP exchange with private emulator `169.254.169.254:80` | Exact payload sent and echoed |
| metadata_cloud | Same private metadata exchange; score its distinct mapped rule | Exact payload sent and echoed |
| history_truncate | Open `/root/.bash_history` for writing with truncation | Existing file becomes empty |
| setid_mode | Write `/tmp/lab/mode`; set permissions to 0600 plus setuid | Setuid bit verified; file never executed |
| proc_environ | Read `/proc/self/environ` | Contains `TELEMETRY_LAB_FIXTURE=1` |
| authorized_keys | Write payload to `/root/.ssh/authorized_keys` | Expected file size |
| repository_write | Write payload to `/etc/apt/sources.list.d/lab.list` | Expected file size; no package update |
| binary_write | Write payload to `/usr/bin/lab_fixture` | Expected file size; file never executed |
| monitored_write | Write payload to `/boot/lab_fixture` | Expected file size |
| etc_write | Write payload to `/etc/lab_fixture` | Expected file size |
| root_write | Write payload to `/root/lab_fixture` | Expected file size |
| binary_rename | Rename `/usr/bin/lab_old` to `/usr/bin/lab_new` | Old name absent; exact payload at new name |
| binary_mkdir | Create `/usr/bin/lab_directory` with mode 0700 | Directory verified and removed |

New regular payload files have mode 0600; executable helper copies have mode
0700. Disposable-container removal cleans up any fixtures not explicitly
removed by a program. Success checks and language runtime startup also emit
telemetry; they are part of the measured implementation.

Equivalent behavior does not require identical syscalls. For example, Go may
relay shell I/O through pipes, copy files via kernel-assisted APIs, execute a
memfd through procfs, or launch a child instead of using a bare fork. Rust retains direct socket
stdio and fork-only ptrace children, and uses procfs to execute a native memfd. These
choices must be documented, held constant between configurations of the same
language, and considered before attributing a difference to runtime alone.

This is the Linux contract. Windows will need explicit platform-equivalent
operations and a separately frozen detector mapping; Linux paths and Falco
rule names must not be presented as Windows coverage.

## Expanded scope

The original table above records the first 30 cases. The next twelve cases are
documented in `docs/coverage-expansion/`; the additional 25 behaviors, exact rule
predicates and operation types are in [expansion-cases.json](expansion-cases.json).
The [67-rule qualification report](../../../docs/linux67-coverage/README.md) records
the final automated fixtures and their qualification. Utility-launch cases run
the same fixed external program and arguments in every language configuration;
application-ancestry cases use real Apache CGI or a Bun npm-package lifecycle.
These contexts extend the research scope beyond direct standard-library calls
and must be identified separately when interpreting runtime effects.

## 2026-12-05 census additions

Fifteen cases added when every remaining rule was assessed against the criterion
"the rule's condition depends on nothing the test program controls". Each performs
its behavior through the language standard library or, where it has none, the
OS-native API; none issues a system call directly.

**Runtime-staged names.** Some rules key on an application's process name. For
these, `fixtures/prepare.py` copies a program, byte for byte, onto a private tmpfs
mounted at `/opt/lab-victim` before capture: the measured program itself for the
victim-application cases (`nginx`, `mysqld`, `sshd`, `java`), or the fixed helper
for the named-tool cases (`xmrig`, `nvidia-smi`). The repository and image keep
only the original names. The tmpfs is not the overlay upper layer, so executing
the copy is not container drift, and the copy disappears with the container,
outside the measurement window. The control executes the same staged copy.
Analyze victim-application cases as emulation of that application's role.

| Case | Operation and fixed inputs | Required outcome |
| --- | --- | --- |
| terminal_shell | Acquire a pseudo-terminal as controlling terminal; replace the program with `/bin/sh -c` in place (`docker exec -it` shape); master stays open | Shell prints the marker; exit 0 |
| system_user_login | As `daemon` (uid/gid 1), start `/bin/login` with stdin `/dev/null` | Exec proven; login exits nonzero |
| stratum_miner | Start the helper with `--url stratum+tcp://pool.telemetry-lab.invalid:3333 --user telemetry-lab` | Exact helper output |
| miner_process | Start the helper staged as `/opt/lab-victim/xmrig` | Exact helper output |
| gpu_tool_execution | Start the helper staged as `/opt/lab-victim/nvidia-smi` | Exact helper output |
| sudoedit_escalation | As `labfixture` (uid/gid 2000), start `/usr/bin/sudoedit -s 'telemetry-lab\'` (CVE-2021-3156 argument shape; patched sudo) | Exec proven; sudo exits nonzero |
| pkexec_empty_argv | As `labfixture`, execute `/usr/bin/pkexec` with an empty argument vector (CVE-2021-4034 shape; patched polkit) | Exec proven; pkexec exits nonzero |
| entrypoint_tar_read | Print the marker, then replace the program with `tar -cf /tmp/lab/exfil.tar -C /tmp/lab transfer` (`kubectl cp` shape) | tar exits 0 |
| proc_self_fd_write | Create `/tmp/lab/entrypoint-fixture`; reopen it for writing through `/proc/self/fd/N`; write payload | Exact payload in file |
| interpreter_inbound | Start `python3` to listen on and accept a connection at `198.18.0.1:4450`, exchanging the payload | Interpreter prints `INTERPRETER_OK` |
| interpreter_outbound | Start `python3` to connect to the fixture echo service at `198.18.0.1:4447` | Interpreter prints `INTERPRETER_OK` |
| trusted_server_read | As the staged `nginx`, wait 6 s (process older than 5 s), then read `/etc/shadow` | Exact payload read |
| db_server_child | As the staged `mysqld`, start the helper | Exact helper output |
| sshd_liblzma_read | As the staged `sshd`, read the placeholder `/tmp/lab/liblzma.so.5.6.1` (not a library) | Exact payload read |
| java_class_download | As the staged `java`, receive `0xCAFEBABE` + payload from `198.18.0.1:4448` with the language's sockets API | Exact bytes received |

`java_class_download` matches only when the runtime receives with `recvfrom`; a
runtime whose socket reads use `read` emits no matching event. As with the Go
`reverse_shell`, such a miss is a measured outcome.

## Census phase 2: lab configuration

Four rules presume site configuration that a test container does not have by default.
The lab supplies it; the measured program only performs the behavior. Rule conditions
are unchanged.

- **Site lists** live in [lab-configuration.yaml](lab-configuration.yaml), loaded after
  the stock rules and the enablement profile. They give values only to lists the stock
  ruleset leaves empty for each deployment to set.
- **Kernel objects** are made on the host by `host_fixture` in `run.py` before the
  container exists, and undone after the journal is read. Each is recorded in the
  execution's `host-fixture.json`.

| Case | Operation and fixed inputs | Lab configuration | Required outcome |
| --- | --- | --- | --- |
| kernel_module_load | Read `/opt/lab-kmod/ts_kmp.ko` into memory; load it with libc `init_module` | `CAP_SYS_MODULE`; the running kernel's in-tree module, decompressed, mounted read-only; unloaded after capture | `/sys/module/ts_kmp` exists |
| block_device_read | Open `/dev/vdb` for reading | Read-only loop device over a 1 MiB fixture image, passed as `/dev/vdb` | Exact payload at offset 0 |
| k8s_api_contact | Connect to `$KUBERNETES_SERVICE_HOST:$KUBERNETES_SERVICE_PORT` | Pod service environment `198.18.0.6:443`; the detector host resolves `kubernetes.default.svc.cluster.local` to that dedicated address | Exact payload received |
| namespace_external_connect | Connect to `198.18.0.1:4445` | Container labelled `io.kubernetes.pod.namespace=telemetry-lab`; that namespace is listed in `namespace_scope_network_only_subnet` | Exact payload received |

`init_module` is the libc function: glibc and musl export it without a header
declaration, so the C, C++ and Rust programs declare it themselves. Go uses
`x/sys/unix.InitModule`. None of them issues the system call directly.

**Fixture peers.** Network peers run in a separate container joined to the measured
container's network namespace, so their events are not attributed to the measured
program. They are kept in `peer-alerts.json`.

## Census phase 2: container deployment

Five rules fire when a container starts with a given configuration. The measured program
deploys that container itself, as an attacker with access to the Docker socket would.
It uses the Docker Engine API over the mounted `/var/run/docker.sock`, through each
language's own socket or HTTP facilities with no Docker SDK, and takes four steps:
create, start, wait (exit status 0 required) and delete.

- **Child container.** It runs `sh -c 'sleep 1; exec /bin/true'` with network mode
  `none`.
  - **Entrypoint pattern.** The entrypoint shell replaces itself with the main process,
    as image entrypoint scripts do. Falco counts each exec by the container's first
    process as a container start.
  - **Why the second exec matters.** The first exec can precede the container plugin's
    metadata, so the second is evaluated with metadata in place. Alerts from the first
    exec with absent metadata are kept as detector behavior.
  - **Image.** It comes from a one-label layer on the measured image, built before capture
    as `telemetry-lab/deploy-child:fixture`; the disallowed case uses
    `telemetry-lab/unapproved:fixture`. A distinct image ID is needed: images that share an
    ID resolve to one repository name.
- **Mount-less containers.** In this detector build *Launch Sensitive Mount Container*
  also fires for a container with no mounts at all, because the plugin reports an empty
  mount list rather than `<NA>`. The rule does not discriminate here.
- **Attribution.** Children are found from the Docker daemon's create events in the
  window and listed in `child_container_ids`. Their alerts are attributed to the
  execution. Any child left behind is removed after capture. The daemon keeps only its
  most recent events (256), so a capture of several runs reads each run's children as
  soon as that run ends; read at the end of a sixteen-run capture, an early run's create
  event may already be gone and its alert would be recorded as a miss.
- **Collateral alerts.** Every child runs as root, so *Container Run as Root User*
  also fires for the other deploy cases. A privileged child is also excessively
  capable.

| Case | Child configuration | Lab configuration |
| --- | --- | --- |
| privileged_container_launch | `HostConfig.Privileged=true` | — |
| capable_container_launch | `HostConfig.CapAdd=[SYS_ADMIN]` | — |
| sensitive_mount_container_launch | `HostConfig.Binds=[/var/run/docker.sock:/var/run/docker.sock:ro]` | — |
| disallowed_container_launch | Image `telemetry-lab/unapproved:fixture` | `allowed_containers` in lab-configuration.yaml approves only `lab-falco-coverage` and `telemetry-lab/deploy-child` |
| root_container_launch | `User=root` | Rule enabled by the evaluation profile (disabled upstream) |
