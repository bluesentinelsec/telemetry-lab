# lab-environment

An AWS CDK app that deploys the disposable lab for the telemetry-lab study: one
**Debian 13** host and one **Windows Server 2025** host, both `x86_64`, in a
dedicated minimal VPC. It is designed to be deployed and torn down frequently,
and to run under **any** AWS account with no code changes.

## What it deploys

| Host | AMI source | Instance | Root disk |
|---|---|---|---|
| Debian 13 (trixie) | Debian owner AMI, resolved by name/owner filter | `c7i.xlarge` | 150 GiB gp3 |
| Windows Server 2025 | `Windows_Server-2025-English-Full-Base` SSM parameter | `c7i.xlarge` | 150 GiB gp3 |

Plus a dedicated VPC (public subnets, internet gateway, **no NAT gateway**) and
one egress-only security group per host (all outbound, **zero inbound**).

Both hosts come up **detection-ready** via user data, with the solutions under
test installed at their **latest** release (not pinned — see *Provenance* below):

| Host | Detection stack | Role |
|---|---|---|
| Debian 13 | **Falco** (modern-eBPF driver, default + incubating + sandbox rules) | syscall-level detector |
| Windows Server 2025 | **Sysmon** (documented collection profile) + **Hayabusa** (bundled Sigma ruleset) | event-level detector |

Both hosts also fetch the latest **telemetry-lab release bundle** (`tmon`, `tap`,
`ttp-primitives`, substrate manifests) at boot and extract it under `/opt/lab`
(Linux) / `C:\lab\telemetry-lab` (Windows), so a fresh host is experiment-ready.

The Debian host additionally installs **Docker** (standard/rootful) and builds a
**constant substrate base image** (`lab-substrate:13` — `debian:13` + every
runtime the dynamically-linked substrates need). `ttp_composite` techniques
detonate in this one image across the whole substrate matrix — Falco's native
deployment, and the confound control that keeps the container a fixed offset
rather than a per-substrate variable. The image digest is recorded in the
inventory.

These OS/instance choices mirror the CI runners so the runtime substrate matches:
Debian 13 is the `debian:trixie` container CI builds in, and Windows Server 2025
is the `windows-2025` runner.

## Run the full experiment (hands-off campaign)

One command freezes the inputs, deploys the lab and starts both host queues. After it
returns, the hosts finish the whole matrix without this machine:

```sh
cd lab-environment && npm ci
python3 scripts/campaign.py start --release v0.9.0 --repetitions 200   # or --from-ci / --bundles DIR
python3 scripts/campaign.py status     # progress from S3 + EC2, any time, from any machine with the state dir
python3 scripts/campaign.py resume     # after an interruption: restart hosts, retry unresolved slots
python3 scripts/campaign.py verify     # check every host against the plan; write the campaign index
python3 scripts/campaign.py destroy    # separate, explicit teardown; the archive is kept
```

### Host pools (finish sooner)

A single host per OS runs every measurement one after another, so 200 repetitions take days.
`--linux-hosts N --windows-hosts M` deploys a pool of identical hosts per OS that share the
repetitions:

```sh
python3 scripts/campaign.py start --release v0.9.0 --repetitions 200 --linux-hosts 67 --windows-hosts 40
python3 scripts/campaign.py status --hosts   # every host; without --hosts only hosts needing attention
```

- **Nothing runs concurrently on a host.** Speed comes only from more hosts: each one still runs
  one program at a time, so telemetry and alert attribution are exactly as on a single host.
- **Each host runs complete repetitions**: every case, build and mode, in its own randomized
  order from a seed derived from the campaign seed. Differences between hosts are therefore
  spread evenly over the builds. On Windows each host also starts the build rotation at its own
  offset.
- **Hosts are identical**: same image, instance type, subnet and release bundle; they differ
  only in their share (`repetitions`, `seed`) recorded in `campaign.json` under `hosts`.
- **Evidence per host**: `linux/hosts/NNN/` and `windows/hosts/NNN/` under the campaign prefix,
  each with the same layout a single host writes under `linux/` and `windows/`. Every
  measurement records its host id (`linux-003`). Repetition numbers are local to a host;
  `verify` writes `index.json`, which lists each host's folder, instance, seed and the global
  repetition numbers its local repetitions stand for, after checking every host's accepted
  counts and archives against the plan.
- The repetitions need not divide evenly: the first hosts take the remainder.
- One campaign at a time per region still holds: the pool is one stack with one reservation.

### Machine images (start measuring sooner)

A stock host spends its first minutes provisioning: on Debian about 8 minutes building the
pinned collector fix, on Windows the fixture setup and the Defender-removal reboot. `bake`
turns the first host of a *finished, complete* campaign into a machine image, so the hosts of
later campaigns start with that work done:

```sh
python3 scripts/campaign.py bake                      # after `verify`, before `destroy`
python3 scripts/campaign.py start --release v0.9.0 --debian-ami-id ami-... --windows-ami-id ami-...
```

- `bake` starts the host if it stopped, removes everything the campaign put on it (queue,
  bundle, evidence, campaign description), stops it and creates the image with the AWS CLI.
  The source host cannot resume afterwards, which is why it must be complete.
- The image holds **no campaign and no release bundle**. Every host still stages its frozen
  bundle, verifies every digest, and records its own inventory. First-boot provisioning runs
  again and finds its work done: the collector fix is reused only if its recorded input and
  binary hashes match, Windows fixtures are skipped only if the image was baked from the same
  provisioning commands, and the queue still refuses to measure while Defender exists.
- Each image is described in `s3://telemetry-lab-archive-<account>-<region>/images/<ami>.json`
  (source campaign and instance, base image, kernel or OS build, package list hash, collector
  fix hashes). A campaign's `campaign.json` records the image IDs it used.
- An image freezes the packages installed at bake time. Bake again for a new release, or when
  you want current packages; images cost only their snapshot storage.
- Hosts need a volume at least as large as the image's (`--disk-gib`, default 300).

Releases and `start --from-ci` select the newest run of each component on
`main`. They wait up to two hours per pending run and stop on failure,
cancellation, or missing or expired artifacts. With `--branch <branch>`,
only workflows with no runs on that branch default to `main`.

To override individual components, use the **builds** field in the manual
Release workflow or pass `--builds build-cpp=49845384148,build-rust=49845384445`
with `--from-ci`. Each value is an Actions run ID or a full 40-character
commit SHA. A SHA selects the newest run at that exact commit on the requested
branch. Use a run ID to distinguish builds of the same commit. Other workflows
still use their latest runs. The campaign manifest records the selected IDs
and branches.

| Host | Queue (sequential, one program at a time) | Started by |
|---|---|---|
| Debian 13 | TTP primitives, then TTP composites (Falco, pinned collector fix) | `telemetry-lab-campaign.service` (systemd, survives reboots) |
| Windows Server 2025 | five composite profiles (single-host study controller), then TTP primitives | `TelemetryLab-Queue` (SYSTEM scheduled task at boot and every 5 min; survives reboots) |

- **Repetitions are accepted measurements** per test x build x mode. Collector loss,
  failed attribution and other invalid attempts are retained under `suspect/` and
  replaced (bounded, nine attempts per pass, up to three passes). Valid detection misses
  and control alerts are outcomes and are never re-run. Integrity failures stop a cohort.
- **Execution order** is randomized per repetition block by the recorded seed and logged
  in each cohort's `plan.json`.
- **Inputs are frozen**: the release bundles, the pinned Windows tools (`python.zip`,
  `sysmon.zip`, `detector.zip`; pass `--tools DIR` once, they are then kept under
  `tools/` in the archive), the Windows study payload and the campaign description are
  uploaded before deployment. Hosts verify every digest.
- **Permanent archive**: `s3://telemetry-lab-archive-<account>-<region>/campaigns/<id>/`
  (created on first use: private, encrypted, versioned, never deleted by the tool).
  Each host publishes `status.json` (heartbeat), per-cohort `raw.tgz` + SHA-256,
  runner summaries, inventories and `done.json`. Windows composite blocks stream to
  `windows/composites/studies/<study>/` as they finish.
- When its queue finishes, each host stops itself once (`--keep-running` disables this).
- **No stalls on Windows.** EC2Launch only runs the first-boot setup. It registers the
  administrator study task and two SYSTEM scheduled tasks: `TelemetryLab-Queue` (at boot
  and every 5 minutes, never overlapping) runs the phases in order and owns every planned
  reboot; `TelemetryLab-Watch` (every 10 minutes) publishes `windows/heartbeat.json` and
  reboots a host whose measurement files have not changed for 90 minutes (at most three
  times per generation). Automatic Windows Update, Store updates and the Microsoft Edge updater are off. `status`
  marks a host STALLED when its heartbeat is stale or its measurements stop changing,
  and `resume` restarts a stopped queue or reboots a hung one.
- **Execution order is random on both operating systems.** Each host has its own seed, derived
  from the campaign seed and recorded in the campaign index. The Linux runner and the Windows
  primitive runner shuffle their plans with it. For the Windows composites the seed draws the
  order of the builds in each block and the order of the cases and modes in each capture; every
  `plan-N.json` records the order that ran and `started.jsonl` records the seed.
- **A Windows host retries unresolved work itself.** When a generation finishes with
  unresolved slots, the host reopens them, advances the generation and reboots, up to three
  generations (`max_generations` in the campaign description). Later generations reuse every
  accepted measurement, so a retry runs only the unresolved slots. `status` shows such a host
  as `retrying unresolved work`; it publishes `done.json` only for its last generation. In the
  v0.7.1 200-repetition campaign 20 of 100 hosts needed this once: Sysmon reported the WMI
  consumer of two cases as a filter event carrying an earlier object's name until a reboot
  (issue #156).
- **No antivirus in the measurement.** First-boot setup excludes the lab paths, turns off
  Defender's real-time and behavior monitoring and removes the feature; the queue reboots
  once to finish the removal and refuses to measure while the `WinDefend` service exists.
  A measurement interrupted by a reboot resumes in place: the composite harness reuses its
  evidence folder, and the local profile removes copies left at fixture paths when their
  hash matches a measured program (recorded in `stale-fixture.json`).
  The stack and volumes remain until you run `destroy`.
- Windows uses the qualified Server 2025 AMI in us-west-2 by default (hash-pinned
  fixtures); pass `--windows-ami-id` elsewhere. Debian uses the latest Debian 13 AMI.
- The controller keeps local state under `~/telemetry-lab-campaigns/<id>/`
  (`TELEMETRY_LAB_CAMPAIGNS` overrides it).

## Prerequisites

- Node.js 18+ and npm
- AWS credentials for the target account (`aws sts get-caller-identity` should succeed)
- The account/region **bootstrapped** once for CDK (below)

## Deploy

For Linux-only qualification without provisioning the Windows host, pass
`-c linuxOnly=true`. Use `-c stackName=FalcoCoverageValidation` to keep a
temporary validation deployment separate from the normal lab stack. Use `-c windowsOnly=true -c stackName=WindowsCValidation` for Windows-only
qualification. The two OS-only switches are mutually exclusive. Defaults
still provision both operating systems under `LabEnvironmentStack`.

```sh
cd lab-environment
npm install

# One-time per account+region:
npx cdk bootstrap

# Preview the CloudFormation, then deploy:
npx cdk synth
npx cdk deploy

# Tear it all down (VPC, instances, everything):
npx cdk destroy
```

## Portability

The app hardcodes nothing account- or region-specific, so a different
practitioner just points their credentials at their own account and deploys:

- **Account** comes from the deploying credentials (`CDK_DEFAULT_ACCOUNT`).
- **AMIs** are resolved dynamically (Debian by owner+name filter; Windows by SSM
  parameter), never by a hardcoded AMI ID, so they are correct in any region.
- **No key pairs, no pre-created S3 buckets, no hardcoded resource names** — so
  there is nothing to set up by hand and nothing that can collide with another
  account (e.g. globally unique S3 bucket names).
- `cdk.context.json` is git-ignored so the Debian AMI lookup re-resolves per
  account instead of pinning to whoever synthesized first.

## Configuration

Defaults are set for this study; override any of them at deploy time without
editing code:

| Setting | Default | Override |
|---|---|---|
| Region | `us-west-2` | `-c region=us-east-1` |
| Instance type | `c7i.xlarge` | `-c instanceType=c7i.2xlarge` |
| Root disk (GiB) | `150` | `-c diskGiB=100` |

```sh
npx cdk deploy -c region=us-east-1 -c instanceType=c7i.2xlarge -c diskGiB=100
```

## Access (SSM)

Both hosts are managed via AWS Systems Manager — no inbound ports, no SSH keys.
Each carries the `AmazonSSMManagedInstanceCore` permissions; Windows Server ships
the SSM agent, and Debian installs it at boot. Once the instances register
(`aws ssm describe-instance-information`), run commands with `aws ssm
send-command` or open a shell with `aws ssm start-session --target <id>`.

## Provenance (inventory)

Each host self-inventories as the **last provisioning step**, writing a
deterministic `inventory.json` — version + SHA-256 + path for every significant
component (the telemetry-lab release and its `tmon`/`tap`/`ttp_primitives`, the
detectors, and the OS):

| Host | Inventory file | Written by |
|---|---|---|
| Debian 13 | `/opt/lab/inventory.json` | `scripts/inventory-linux.sh` |
| Windows Server 2025 | `C:\lab\inventory.json` | `scripts/inventory-windows.ps1` |

Both scripts are embedded into user data at synth (the files under `scripts/` are
the source of truth). Because the lab consumes **latest** dependencies (so it
never breaks on an upstream change), this per-host inventory — not a version pin —
is what establishes reproducibility: an experiment completes within a day, and the
file records exactly what ran.

**`tap` consumes it.** When `tap` finds an `inventory.json` co-located with the
telemetry it analyzes, it embeds it under `provenance` in `analysis.json` and
renders it as a Provenance section in `report.md` — so every result traces back to
the exact versions + hashes that produced it. Collect `inventory.json` alongside
raw telemetry so it travels with the data.

## Validate the deploy

`scripts/validate-linux.sh` / `validate-windows.ps1` prove the detection pipeline
actually fires, end to end (Falco canary + `/etc/shadow` rule on Linux;
Sysmon → EVTX → Hayabusa/Sigma on Windows). Run them over SSM after a deploy:

```sh
# Linux (Falco): canary rule + read /etc/shadow -> expect an alert
aws ssm send-command --instance-ids <debian-id> \
  --document-name AWS-RunShellScript \
  --parameters commands="bash /path/validate-linux.sh"

# Windows (Sysmon + Hayabusa): recon + Run-key write -> expect >=1 Sigma detection
aws ssm send-command --instance-ids <windows-id> \
  --document-name AWS-RunPowerShellScript \
  --parameters commands="powershell -File C:\\lab\\validate-windows.ps1"
```

## Scope and deferrals

Still deferred (not part of this app yet):

- **Per-experiment overrides**: swapping in a specific pinned telemetry-lab build
  (rather than latest) for a given experiment run is done by re-staging the
  bundle, not by this app.

## Cost note

Two `c7i.xlarge` instances run roughly ~$0.20/hr (Debian) and ~$0.30/hr
(Windows, with license); gp3 storage is a few dollars/month per volume. The lab
is meant to be torn down when idle, so cost is per-use. A public-subnet VPC with
no NAT gateway adds nothing.

### Stream-deletion collection

The authored [Sysmon profile](config/sysmon.xml) is embedded into CDK user data
and applied by the coverage-expansion staging command. It excludes only
`:Zone.Identifier` from Event 23 archival and retains Event 26 deletion logging.
Controlled Sysmon 15.22 diagnostics showed archival could leave that stream
present despite a successful deletion return. The selected stock Hayabusa rule
accepts either event ID; its predicate remains unchanged. All other configured
event classes and archival behavior are retained. Profile bytes are frozen in
each campaign and before/after reload evidence is archived.

## Windows driver-load qualification (issue 93)

Windows user data provisions a hash-pinned, Microsoft-signed copy of the installed Beep driver under `%ProgramFiles%\TelemetryLabDriver93`. The app records its source, version, SHA-256, and signer in `provenance.json`. Each attempt registers a demand-start lab service for a fresh copy, starts it from the measured executable, checks its running state, unloads it, and deletes the service. The original Beep service retains its configuration. During disposable collection the staged images live until stack teardown so asynchronous Sysmon processing can finish.

From the repository root, use build artifacts from the feature commit's **Build Windows native composites** workflow and the study's three archived ZIPs. The packager verifies the inputs and selects the one driver case across the eight runtime builds.

```sh
gh run download "$WINDOWS_BUILD_RUN" --pattern 'composite-windows-*' --dir "$BUILDS"
python3 lab-environment/scripts/package-driver93.py --builds "$BUILDS" \
    --detector "$HAYABUSA_ZIP" --python "$PYTHON_EMBED_ZIP" --sysmon "$SYSMON_ZIP" \
    --output "$PAYLOAD_ZIP"
cd lab-environment
npm ci
npx cdk deploy -c windowsOnly=true -c windowsQualificationOnly=true \
    -c region=us-west-2 -c windowsAmiId=ami-00ce2b1e465187776 \
    -c stackName=WindowsIssue93 -c qualificationPayload="$PAYLOAD_ZIP" \
    --outputs-file outputs.json
```

Use an absolute path for `PAYLOAD_ZIP`. CDK stages the payload and runs collection at boot. The stack's `DataBucketName` output identifies the private bucket containing `native-qualification/evidence.zip`. Fetch the current run after boot, then inspect `status.txt`, the requested rule in `scope.json`, and each runtime's `qualification.json`. On a reused stack, verify the object timestamp and build hashes against the new deployment.

### Windows command-actor and driver cases

Windows user data compiles the fixed command actors into `C:\lab\fixtures\command-actors`, creates an HKLM marker, and exposes one text marker in the read-only `TelemetryLabMarkers` SMB share. The UNC case reads that file over localhost. The cloud security group has no inbound SMB rule. The other actors read the registry marker, serialize a mock service descriptor into the attempt directory, resolve an installer-shaped URL to the local manifest, or serve as the measured program's short-lived calculator-named child. The fixed actors accept only the fixture's declared inputs. The driver-name case loads the previously qualified Beep driver and varies its basename in a neutral directory.

Use the driver qualification command above with repeated `--case` options to package this cohort: `driver_name`, `owned_process`, `registry_actor`, `descriptor_actor`, `package_actor`, and `unc_actor`. The packager verifies each selected binary against the same runtime manifest used by the collector.

### Scratch-device and WMI cases

CDK stages the study-probe asset on every Windows host. Its installer creates an 8 MiB file-backed VHD and writes one 4 KiB marker into the regular VHD file before attaching it. For each scratch-device attempt, the harness mounts that exact file read-only, verifies the backing path, size and read-only status, then assigns a test-only DOS device name. Each measured program can read only the fixed fixture path or reference file and compares exactly 4096 bytes. The harness removes the alias and detaches the VHD at the end of each attempt. The fixed device needs no drive letter.

The same asset supplies the WMI schema and readback script. Each measured runtime writes a typed log-only MOF with a unique consumer name and invokes the installed Windows MOF compiler. A fixed process-start filter binds to a file logger. The active filename contains plain or Base64-encoded text, and the control uses a neutral label. The harness verifies the binding and destination, then deletes the binding, consumer and filter by attempt identity. The collector joins the creation event by name, type, destination and registration time.

Package these cases with `--case scratch_read --case wmi_log_text --case wmi_log_encoded` using the same pinned CDK qualification procedure.

### Retained executable marker

CDK compiles a single-purpose local actor from the study-probe asset and records its SHA-256 at install time. For each attempt the harness verifies the immutable template and creates a fresh backing copy and one redundant NTFS link. It checks their shared file identity. Both modes launch the actor using a native process call and release only that redundant entry. The control launches the original path. The active program launches the redundant path. The actor takes no arguments and refuses to operate unless the two fixed filenames refer to the same file with exactly two links. The readback records the surviving backing file's link count, then preserves that file under a unique name and verifies its file ID and digest. Sysmon archival can add a link. Use `--case retained_marker` with the Windows qualification packager.

The Windows campaign runs the frozen-profile marker trial sequentially across all eight builds on one VM. Each build uses the compiled marker template from the UCRT CI artifact. Retain the instance ID and capture order when comparing against earlier data collected on separate runtime hosts. [Single-pair campaign instructions](../scripts/experiment/README.md)

### Supplemental marker-blocking profile

Issue #91 uses a separate qualification host with one addition to the frozen Sysmon configuration. The supplemental profile enables FileBlockShredding only for `C:\lab\blocking-probe\marker.txt`. The ordinary Windows qualification retains the original profile and its digest. Run this case alone. Its detections belong to the supplemental results.

Download the official SDelete 2.06 ZIP to the packaging workstation. Add `--case blocked_marker --sdelete-archive /path/to/SDelete.zip` to the packaging command above. The packager verifies the ZIP and x64 executable SHA-256 and embeds the signed x64 file in the private CDK payload. The Windows bootstrap checks the publisher, binary digest and profile digest before installing the fixture. The repository stores no vendor binaries. [Microsoft SDelete](https://learn.microsoft.com/en-us/sysinternals/downloads/sdelete)

The harness checks the running Sysmon configuration, creates one new 8192-byte file and records its digest. Each language starts the vendor binary directly with its fixed marker argument or requests usage in the control. The analyzer requires a Sysmon 28 for that file from the identified vendor child and joins its record number to the selected rule. The behavior receipt includes the vendor exit code and the marker's post-operation digest or absence.

Across eight runtime builds, the vendor removed the disposable marker and the sensor recorded Event 23 in every active attempt. Event 28 remained unobserved and #91 remains open. [Measured outcomes and supplemental profile trials](../docs/windows-rule-selection/amendment-01/blocking-profile.md)

For the single-marker Server 2022 comparison, use a fresh stack and the archived
diagnostic input ZIP (digest in the measured outcomes above). It contains the
two vendor inputs, the marker-only Sysmon XML and the single-operation
PowerShell collector. The [diagnostic source and input manifest](scripts/marker-diagnostic/)
preserve the exact scripts, profile and member hashes from both runs. To rebuild
the inputs, place the listed Sysmon ZIP at `sysmon.zip`, extract `sdelete64.exe`
from the supplemental vendor ZIP, and add the two tracked files at the paths
listed in `members.json`. Verify all four hashes before packaging. Repacking
can change the outer ZIP hash. From `lab-environment/` run:

```sh
npx cdk deploy -c region=us-west-2 -c stackName=WindowsMarker2022Comparison \
  -c windowsOnly=true -c windowsQualificationOnly=true -c windowsMarkerDiagnostic=true \
  -c windowsAmiId=ami-0067d2937ffc21a69 -c qualificationPayload="$DIAGNOSTIC_ZIP" \
  --outputs-file outputs.json
```

Use an absolute path for `DIAGNOSTIC_ZIP`. The diagnostic switch skips the
unrelated Server 2025 Beep-driver fixture. Fetch `native-qualification/evidence.zip`
from the stack's data bucket. The collector exports the attached filters,
live profile, marker and vendor receipts, and the raw Sysmon event window.

### Version query under LocalSystem

Package only `--case inherited_shell` with the Windows packager above. From
`lab-environment`, deploy a dedicated host with that payload.

```sh
npx cdk deploy -c stackName=WindowsVersionQuery -c windowsOnly=true \
    -c windowsQualificationOnly=true -c windowsSystemVersionQuery=true \
    -c windowsAmiId=ami-00ce2b1e465187776 -c region=us-west-2 \
    -c qualificationPayload="$PAYLOAD_ZIP" --outputs-file outputs.json
```

EC2Launch runs setup as Administrator and the version-query collection as
LocalSystem. The runner checks the requested case and its Windows identity
before starting the experiment. Each active program starts the system command
interpreter for a fixed version query using its inherited account. The paired
control uses the same binary and account and skips child creation. The target
alert must join to the direct child's process-creation record. The harness also
runs a reference version query for readback, which has a different parent.

### Renamed component image

Use the Windows qualification packaging and deploy commands above with
`--case component_image`. The packager retrieves the qualified x64
`comsvcs.dll` from Microsoft's symbol service and checks its SHA-256. For an
offline assembly, pass `--component-image /path/to/comsvcs.dll` to the same
packager. Both paths require identical bytes. CDK delivers the file with the
qualification payload and its boot runner verifies and stages the copy in
`%ProgramFiles%\TelemetryLabComponents`. The Windows host can qualify this case
with only private S3 access.

All four language implementations map an attempt-specific copy into their own
rundll32.exe-named process using the Windows loader with initialization and
import resolution disabled. They report the mapped path and release the image.
The same-binary control skips the map. The collector waits up to 120 seconds for
Sysmon to publish the exact mapped path before exporting that runtime's records.
Detector evaluation still uses the original Sysmon profile and Sigma rule.

The source is the x64 System32 component shipped in Microsoft Server Core
`10.0.17763.1697`. Its SHA-256 is
`0b1990ca82e3df88ab60bd349d41a1794c4c5a5195324f1aac80e721678b1ab3`.
Its import hash is `eadbccbb324829acb5f2bbe87e5549a8`, the Windows 1809 value in
the selected rule. The component layer contains the identical file and
Microsoft's signed KB4598230 package 1846 catalog. Windows verified the catalog
signature. The catalog member's Authenticode SHA-256 matches the PE image.
[Microsoft distribution manifest](https://mcr.microsoft.com/v2/windows/servercore/manifests/10.0.17763.1697-amd64) · [Microsoft symbol service copy](https://msdl.microsoft.com/download/symbols/comsvcs.dll/6E956A421a7000/comsvcs.dll)

During CDK setup the PowerShell boot process maps the installed component
once under its original basename with initialization disabled. Setup verifies
its native image-load record, actor and digest before starting the first
measured window. This gives every measured runtime an already-observed image.
The readiness record is saved separately in `component-readiness.json`.

### Mock KeePass console shutdown

For the selected KeePass remote-thread rule, package `--case keepass_console`
with the Windows qualification packager and deploy that payload on a Windows
qualification host. CDK compiles the mock KeePass.exe and records its digest
on both the standard Windows lab host and the qualification host.
Each measured parent starts the mock in a new process group in its own console.
After the child signals readiness, the active parent requests graceful shutdown
with Ctrl+Break. The control asks the same child to finish through a file marker.
The child records how it exited, and its PID must agree with the parent receipt.

For active credit, the collector joins Sysmon Event 1 to the measured parent
and the verified mock's digest, PID and process GUID. It then requires Event 8
from the Windows console broker (csrss.exe, CtrlRoutine) targeting that child
during the attempt, with the selected rule ID on the same record. A control also
requires the owned child's start. Any selected alert on a thread event targeting
that control child counts against the control. Runtime attribution covers the
parent's process launch and shutdown request. Windows creates the thread.

### Uncommon remote-thread target, issue 103

Use the Windows qualification packager with `--case debugger_attach` and the standard Windows qualification CDK deployment above. The existing study-probes asset supplies the mock print worker source. Boot compiles it as `C:\lab\fixtures\print-worker-mock\spoolsv.exe` and records its identity and SHA-256. Windows CI installs the same fixture.

Each measured binary starts its own worker. Both modes wait for the ready marker and close the worker through the same finish marker. In active mode the parent also attaches using the documented Windows debugger interface, observes the initial first-chance breakpoint, resumes the event and detaches. The control omits the debugger session. The program reports the worker PID and breakpoint or control receipt, and the worker records a normal exit. The parent accepts only a mode and the harness's two unused arguments. The executable path is fixed and the observed PID comes from the child it launched.

Qualify an active result on the exact selected rule UUID and Event 8 record ID. Match the source and target to independent Event 1 records by GUID, PID, path and binary hashes. The raw interval, detector CSV and per-build qualification results are in the standard private evidence ZIP. The C and C++ implementations compile the same Windows debugger event loop with their respective toolchains. Go and Rust call the Windows API directly from their own runtimes.

### Debian provisioning with VPC Block Public Access

For a Linux-only run in a region using ingress-only VPC Block Public Access, deploy with `-c linuxOnly=true -c linuxNatEgress=true`. Debian boots in a private subnet and reaches package mirrors, Systems Manager, and the image registry through one managed NAT gateway. The gateway incurs AWS hourly and data processing charges until stack destruction. The account's public access policy stays in force.

Windows primitive validation uses the default ETW symbol decoder. On an ingress-blocked account, supply `-c natEgress=true` to give the host outbound access to Microsoft symbols and Systems Manager. This option is also available for paired deployments. Offline qualification uses its own isolated subnet.

Additional campaign stacks can reuse the private subnets of a deployed lab with
`-c networkStack=NAME -c natEgress=true`. The named CDK lab must have been
deployed with NAT egress in the same account and region. This avoids allocating
a VPC, internet gateway and NAT gateway for each profile. Each study host still
gets a separate security group with zero inbound rules. Destroy dependent host
stacks before destroying the stack that owns the network.
