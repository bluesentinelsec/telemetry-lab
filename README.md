# telemetry-lab

A reproducible laboratory for measuring how a program's **build configuration**
(its language runtime and C library) shapes the endpoint telemetry it emits and
the detection rules it triggers when the **requested behavior is held constant**.

Each platform has eight build configurations across C, C++, Go and Rust.
Disposable Linux and Windows hosts record telemetry and test unmodified
detection rules. Linux uses Falco. On Windows, Hayabusa evaluates Sigma rules
against Sysmon events. One command runs the experiment unattended and archives
the evidence for analysis.

## Experiment data flow

[![GitHub Actions builds the programs. The campaign controller provisions Linux and Windows EC2 hosts. The hosts send primitive traces and composite detection results to S3 for verification and analysis.](docs/architecture.svg)](docs/architecture.svg)

[Full-size diagram](docs/architecture.svg) · [Download the draw.io source](docs/architecture.drawio?raw=true)

The [campaign analysis](scripts/analysis/README.md) uses the verified archive
to compare telemetry and detection outcomes across builds. For a separate
comparison of primitive traces, [`tap`](tap/README.md) normalizes accepted
`tmon` records from both operating systems.

## What is measured

| Term | Meaning |
|---|---|
| **Build** | A language plus its runtime or C library. Linux: C (glibc, musl), C++ (libstdc++, libc++), Rust (GNU, musl), Go (cgo, static). Windows: C (UCRT, MSVCRT), C++ (libstdc++, libc++), Rust (MSVC, GNU), Go (cgo, static). |
| **TTP primitive** | One basic behavior (open a file, start a process, make a TCP connection, ...) plus an `empty` program that only starts and exits. 13 on each platform. Measures telemetry volume and composition. |
| **TTP composite** | A program that performs a technique one named detection rule is written to detect. 89 on Linux (Falco), 56 on Windows (Sigma). Measures whether the rule alerts. |
| **Repetition** | One accepted measurement of a case, build and mode. Invalid attempts are kept and replaced; valid misses are results and are never re-run. |

Every primitive and composite source file opens with a header stating what the
program does and, for composites, the rule under test
([primitives](ttp-primitives/README.md#source-header),
[composites](ttp-composite/README.md#source-header)).

## Repository layout

| Path | Contents |
|---|---|
| [`ttp-primitives/`](ttp-primitives/) | The TTP primitives in C, C++, Go and Rust |
| [`ttp-composite/`](ttp-composite/) | The TTP composites and the per-OS harnesses that run and score them |
| [`tmon-linux/`](tmon-linux/), [`tmon-windows/`](tmon-windows/) | `tmon`, the process-scoped telemetry monitor (eBPF on Linux, ETW on Windows) |
| [`tap/`](tap/) | `tap`, which normalizes `tmon` output to a common schema |
| [`lab-environment/`](lab-environment/) | AWS CDK app for the lab hosts, and `campaign.py`, which runs an experiment end to end |
| [`scripts/experiment/`](scripts/experiment/) | The on-host experiment runner (repetitions, ordering, acceptance) |
| [`scripts/analysis/`](scripts/analysis/) | The analysis pipeline: measurements, statistics, figures and report |
| [`docs/`](docs/) | Rule-selection records, coverage audits and validation evidence |
| [`tools/`](tools/) | Build-configuration verification and review helpers |

## Quick start

The steps below deploy the lab, run every primitive and composite on both
operating systems, and analyze the result. The hosts run without the launching
machine, so it may disconnect after step 2.

### Requirements

- An AWS account with credentials configured (`aws sts get-caller-identity`
  succeeds) and permission to create a VPC, EC2 instances, IAM roles and S3
  buckets. Running a campaign incurs AWS charges.
- AWS CLI v2, Node.js 18 or later, Python 3.11 or later, and the GitHub CLI
  (`gh`, used to download release bundles).
- The pinned Windows tools (`python.zip`, `sysmon.zip`, `detector.zip`) on the
  first run only; see [lab-environment](lab-environment/README.md#run-the-full-experiment-hands-off-campaign).

### 1. Prepare

```sh
git clone https://github.com/bluesentinelsec/telemetry-lab.git
cd telemetry-lab/lab-environment
npm ci
npx cdk bootstrap        # once per AWS account and region
```

### 2. Run the experiment unattended

```sh
python3 scripts/campaign.py start --release v0.11.0 --repetitions 200 \
    --linux-hosts 100 --windows-hosts 100
```

`start` freezes the inputs, uploads them to a permanent archive bucket, deploys
the hosts and returns. Each host then runs its share of the repetitions in a
random order, retries unresolved work itself, uploads its evidence and stops.
With 100 hosts per operating system, 200 repetitions take two to three hours; one
host per operating system (the default) takes days. A small run is a quick way
to check an account end to end:

```sh
python3 scripts/campaign.py start --release v0.11.0 --repetitions 2
```

### 3. Watch progress and verify

```sh
python3 scripts/campaign.py status    # progress per cohort; ends in COMPLETE, FINISHED or STALLED
python3 scripts/campaign.py verify    # check every host against the plan and write the campaign index
```

### 4. Retrieve the raw data

All evidence is in the archive bucket, which the tool creates on first use
(private, encrypted, versioned) and never deletes:

```
s3://telemetry-lab-archive-<account>-<region>/campaigns/<campaign id>/
  campaign.json, index.json      the plan, the frozen inputs and the verified index
  inputs/                        the exact bundles and tools the hosts ran
  linux/hosts/NNN/               per-host raw telemetry, alerts, inventories and receipts
  windows/hosts/NNN/             the same for Windows
  analysis/                      analysis outputs (after step 5)
```

```sh
aws s3 sync s3://telemetry-lab-archive-<account>-<region>/campaigns/<campaign id>/ ./campaign-data/
```

A 200-repetition campaign is large. The analysis in step 5 does not need a
local copy: it runs next to the archive.

### 5. Analyze and retrieve the processed data

```sh
cd ..
python3 scripts/analysis/analysis_host.py up      # a short-lived analysis host next to the archive
python3 scripts/analysis/analysis_host.py run     # measure, compute statistics, draw figures, build the report
python3 scripts/analysis/analysis_host.py fetch   # download the summaries
python3 scripts/analysis/analysis_host.py down    # delete the analysis host
```

`fetch` writes `facts.json` (every number the report cites), `mechanisms.json`,
the figures and the report PDF to `~/telemetry-lab-campaigns/<campaign id>/report/`.
The same files, and the code that produced them, are kept under `analysis/` in
the archive. See [scripts/analysis](scripts/analysis/README.md) for each stage.

### 6. Tear down

```sh
python3 lab-environment/scripts/campaign.py destroy   # deletes the hosts; the archive is kept
```

## Reproducibility

- **Frozen inputs.** A campaign records the release bundles, tool digests, seed
  and repetition count before any host starts, and every host verifies each
  digest.
- **Provenance.** Toolchains are current-stable, not pinned; each build and each
  host records the versions and hashes it used, and that record travels with the
  data.
- **Randomized order.** Every host runs its cases in a random order drawn from
  its own recorded seed.
- **Controls.** Every composite is also run in a control mode that starts the
  program without performing the technique, so an alert can be attributed to
  the technique.
- **One data set per report.** Every number in a report is generated from the
  campaign being analyzed; nothing is carried over from another campaign.

## Building and testing

Releases are built by CI from this repository and published as per-OS bundles on
the [releases page](https://github.com/bluesentinelsec/telemetry-lab/releases).
Each component's README describes how to build and test it locally:
[tmon-linux](tmon-linux/README.md), [tmon-windows](tmon-windows/README.md),
[tap](tap/README.md), [primitives](ttp-primitives/README.md),
[composites](ttp-composite/README.md), [lab environment](lab-environment/README.md),
[experiment runner](scripts/experiment/README.md) and
[analysis](scripts/analysis/README.md).

## Safety

The composites perform real techniques against fixtures inside disposable lab
hosts: loopback or lab-only network addresses, synthetic credentials and inert
payloads. Run them only in the lab environment this repository deploys.

## License

[GNU General Public License v3.0](LICENSE). The vendored Falco rules and the
Sigma rules referenced by the Windows harness keep their own licenses; see
[the Falco rules license](ttp-composite/linux/harness/rules/LICENSE.falcosecurity-rules)
and [the Windows rule license](ttp-composite/windows/harness/RULE-LICENSE.md).
