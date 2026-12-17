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

The primitive and composite entry points document the requested behavior
and, for composites, the rule under test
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

Start with a validation campaign on one Linux and one Windows host. It
exercises every case twice. After deployment the hosts run unattended,
upload evidence to S3 and stop. Stopped hosts retain their disks until
teardown. EC2, storage, NAT gateways and other resources incur charges.

### 1. Prepare the account and tools

- Use AWS CLI v2 with credentials for an account that can deploy CDK stacks
  and create networking, IAM, EC2 and S3 resources. The examples use
  `us-west-2`. Other regions require a qualified `--windows-ami-id`.
- The separate analysis host needs a default VPC with a public default subnet
  and a free subnet range (`--cidr` defaults to `172.31.240.0/24`).
- Install Node.js 20+, Python 3.11+, Git, Bash, curl, zip, and the GitHub CLI
  (`gh`). Authenticate `gh` for GitHub Actions artifact downloads.
- On first use, put the pinned `python.zip`, `sysmon.zip` and `detector.zip`
  in one directory. See the [lab setup](lab-environment/README.md#run-the-full-experiment-hands-off-campaign).
  Allow several GiB locally to stage builds. Raw experiment data stays in S3.

```sh
git clone https://github.com/bluesentinelsec/telemetry-lab.git
cd telemetry-lab/lab-environment
export AWS_REGION=us-west-2
aws sts get-caller-identity
npm ci
npx cdk bootstrap        # once per AWS account and region
```

### 2. Start a small campaign

```sh
python3 scripts/campaign.py start --from-ci --repetitions 2 --tools /path/to/windows-tools
```

Replace the tools path on the first run. Omit `--tools` once the tools are
cached in the archive. `--from-ci` selects the latest main build of each
component and records the run IDs. To reproduce a published bundle, replace
`--from-ci` with `--release` and the desired tag. Linux builds through
v0.11.0 could count worker threads as processes when a worker forked a child.

### 3. Verify the evidence

```sh
python3 scripts/campaign.py status
# After status reports COMPLETE
python3 scripts/campaign.py verify
```

Wait for a successful verification before analysis. For an incomplete
campaign, consult [recovery instructions](lab-environment/README.md).
Commands default to the latest campaign. Pass `--campaign ID` to select another.

### 4. Analyze in AWS and fetch the report

```sh
cd ..
python3 scripts/analysis/analysis_host.py up
python3 scripts/analysis/analysis_host.py run
python3 scripts/analysis/analysis_host.py fetch
python3 scripts/analysis/analysis_host.py down
```

The [analysis](scripts/analysis/README.md) checks the measured rows against
the frozen plan and verified index. It omits statistics that require more
hosts or repetitions than the campaign provides. `fetch` downloads
`facts.json`, `mechanisms.json`, figures and `paper.pdf` to
`~/telemetry-lab-campaigns/<id>/report/`. You can skip downloading raw data.

### 5. Tear down

Run `analysis_host.py down` as shown above even if analysis fails. Then
remove the measurement stack from the repository root.

```sh
python3 lab-environment/scripts/campaign.py destroy
```

The private, encrypted, versioned archive remains at
`s3://telemetry-lab-archive-<account>-<region>/campaigns/<id>/`.

| Archive path | Contents |
|---|---|
| `campaign.json`, `index.json` | Frozen plan and verification receipts |
| `inputs/` | Campaign bundles and study payload |
| `linux/`, `windows/` | Evidence for one host per OS |
| `linux/hosts/NNN/`, `windows/hosts/NNN/` | Per-host evidence when using a pool |
| `analysis/` | Summaries, figures, PDF and analysis code |

### Optional full-scale run

After tearing down the validation stack, check instance quotas and budget.
The following example provisions **200 hosts** and assigns two repetitions
to each host. Run it from the repository root, then repeat verification,
analysis and teardown.

```sh
cd lab-environment
python3 scripts/campaign.py start --from-ci --repetitions 200 \
    --linux-hosts 100 --windows-hosts 100
```

## Reproducibility

- **Frozen inputs.** A campaign records the release bundles, tool digests, seed
  and repetition count before any host starts, and every host verifies each
  digest.
- **Provenance.** Some workflows pin toolchains and others track a stable
  channel. Consult the build metadata and host inventories for the versions
  used in a particular campaign.
- **Randomized order.** Every host runs its cases in a random order drawn from
  its own recorded seed.
- **Controls.** Every composite is also run in a control mode that starts the
  program without performing the technique, so an alert can be attributed to
  the technique.
- **One data set per report.** The report identifies its campaign, input
  bundle hashes and manifest digest. Its measurements come from that campaign.

## Building and testing

Releases are built by CI from this repository and published as per-OS bundles on
the [releases page](https://github.com/bluesentinelsec/telemetry-lab/releases).
For component scope and development instructions, see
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
