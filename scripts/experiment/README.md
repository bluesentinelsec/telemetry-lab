# Experiment collection and replacement contract

Run on one disposable lab host at a time with Python 3.11+ and the usual root /
Administrator collector permissions. Linux composites also require PyYAML
(`python3-yaml` on Debian), as does the existing qualification runner. The runner is included as `experiment/` in
new release bundles; it also runs directly from this repository. The existing
qualification/smoke-test runners remain available for diagnosis and do not fill
experiment quotas automatically.

```sh
python3 experiment/run.py /path/to/bundle /path/to/new-evidence \
  --cohort primitives --repetitions 200 --inventory /path/to/inventory.json
python3 experiment/run.py /path/to/bundle /path/to/new-composite-evidence \
  --cohort composites --repetitions 200 --image lab-falco-coverage:local
```

For Windows primitives, run the same CLI on the Windows host. To launch all
56 Windows composites from the release, use the CDK checkout matching the bundle.
The case set is the amendment-04 implementation roster. The launcher partitions the
56 IDs into 50 standard, three network, one SYSTEM version-query, one supplemental
blocking, and one local process-query case. Each partition uses its qualified detector
and fixtures. On the control machine run:

```sh
python3 experiment/run.py /path/to/extracted-windows-bundle /path/to/new-campaign \
  --cohort composites --repetitions 200 --cdk-app /path/to/telemetry-lab/lab-environment \
  --study-inputs /path/to/verified-tool-zips --region us-west-2 \
  --windows-ami-id ami-00ce2b1e465187776 --stack-prefix WindowsStudy
```

The standard profile provisions the shared private network first. The other four
profiles reuse it. Pass `--network-stack NAME` to use the private subnets and NAT
gateway of an existing CDK lab. Tear down the network owner last.

Repeated standard-profile collection retains a fresh program directory for each
capture on the disposable host. Its CDK root-volume size includes the existing
150 GiB reserve plus up to four full program copies per requested repetition.
The launcher uses the largest uncompressed runtime directory in the actual payload
and records the build sizes and resulting volume size in `profiles.json`.
The 200-repetition calibration filled a 150 GiB Go/cgo root volume at ordinal 108.

For a single interrupted standard partition, the CDK context
`windowsQualificationRuntime` selects one existing build on one fresh Windows
qualification host. Supply the original standard payload with the remaining
repetition range in `repetitions.json` (`first` and `count`). Use a new stack
and output bucket. Record the host change and reconcile repetition IDs before
combining receipts from the two hosts.

The inputs directory contains `python.zip`, `detector.zip` and `sysmon.zip` with the
study hashes. The output directory contains the case partition, payload hashes and
stack outputs. Deployment starts collection. Within each bucket, a partition writes
`measurements/<partition>/rep-<n>/receipt.json` after uploading its compressed raw
capture. The launcher waits for terminal accepted counts in each partition. After resolving a persistent error, repeat the original command with `--resume` to reuse the original hosts, payloads, and accepted slots.
The Event 27 case records both reference and supplemental detector outcomes.
Single-host runs support explicit case subsets appropriate to that host's profile.

`--case NAME` and `--config NAME` can be repeated to select a subset. Repetitions
are per test/configuration and per active/control mode. Linux also includes one
negative-control program per configuration. With multiple hosts, divide the
intended count across hosts explicitly: `--repetitions 200` means 200 **on this
host**, not 200 across a fleet. Blocks are shuffled using the recorded `--seed`.

## Acceptance and retry

- Default: nine total attempts in three rounds. A pending slot waits 60 seconds before attempts four and seven. Configure with
  `--max-retries N`; `--no-retry` (or `--max-retries 0`) disables replacement.
- Collector failure, loss, malformed/truncated telemetry, failed attribution, or
  an identified infrastructure failure is eligible. Recovery and health checks
  precede the replacement. Falco uses the same binary, image, configuration and
  rules; tmon creates a fresh collector session. Sysmon restarts only if stopped.
- A valid missing alert is **accepted**. A valid alert on a control is also
  accepted and reported. Neither is retried to manufacture the expected outcome.
- Native nonzero exit, failed behavior marker, or ambiguous native timeout is
  preserved as a behavioral failure and receives bounded replacement after
  normal fixture cleanup and readiness checks. Persistent failures remain
  unresolved after the retry limit; report their frequency and cause separately.
- Changed artifacts, unknown errors, and unsafe fixture state abort the campaign.
  Retry exhaustion leaves a slot unresolved and exits nonzero. The summary cannot
  claim completion unless every planned slot has an accepted measurement.

Every native composite execution uses a separate case program. Active and control
slots are separate: retrying a failed active measurement never repeats a valid
control. Composite collection defaults to one independently checked capture per execution.
`--batch-size 16` (Linux) or `--batch-size 48` (Windows) optionally shares a
capture/drain/evaluation across serial native executions. Linux keeps a fresh
container per execution and excludes setup by event timestamp; Windows freezes one
runtime's DLLs per group and attributes each attempt by its process GUID. Programs
never run concurrently on one host. Shared capture failure invalidates all affected
measurements. Only invalid slots are replaced, individually, with the ordinary
collector; accepted peers and valid misses are never repeated. Native behavior
failures use the same bounded replacement policy. Batch size and exact execution order are recorded in the
plan. Measure actual throughput; the pilot's timing is not a promise.

## Evidence layout

```
plan.json                  stable planned run IDs and retry policy
provenance.json            frozen inputs and environment
attempts.jsonl             every finalized attempt, including replacements
accepted.jsonl             only accepted attempts; one per resolved slot
summary.json               completion, retries, unresolved slots, per-cell counts
accepted/<attempt-id>/     accepted raw telemetry, logs, health and result
suspect/<attempt-id>/      rejected attempts with the same evidence retained
in-progress/<attempt-id>/  interrupted/unfinalized evidence requiring review
batches/<batch-id>/        shared original captures, health, fixture/cleanup logs
```

Each attempt records its logical run ID, unique attempt ID, replaced attempt ID,
repetition, timestamps and rejection reason. Writes are flushed before evidence
is moved out of `in-progress`. Use `--resume` with the original output directory and unchanged plan and inputs after a repair. The runner reconstructs the indexes from the recorded attempts, quarantines interrupted attempts without a verdict, and schedules outstanding slots. An explicit resume after exhaustion opens a new retry budget and continues the attempt numbers.

For primitive analysis, point `tap` at `accepted/`, **not the campaign root**.
Keep suspect data and the full ledger for operational failure reporting. Accepted
measurements are conditional on collection validity; failures/retries must also be
reported by runtime. Do not pool pilot observations into confirmatory collection.

A shared capture can contain accepted and rejected attempts. Keep it as immutable
source evidence under `batches/`; per-attempt attributed events/alerts and native
results are stored under `accepted/` or `suspect/`. Do not analyze shared captures
as extra independent observations. A terminal interruption remains incomplete;
there is no implicit resume or substitution of prior observations.

## Source layout and target rules

Composite sources are `ttp-composite/<platform>/<language>/<case>/main.*`.
Each entry point names its exact Falco or Sigma target. Platform `harness/`
directories contain catalogs, rules, runners, and qualification records;
language `internal/` directories contain shared helpers and Linux baseline/setup
programs. These support programs are not rule-targeted composite cases.
The old pilot implementations and the `legacy` cohort have been removed.
Release artifact paths retain `<configuration>/coverage/` for compatibility
with archived experiment contracts; that is a binary staging format, not the
source layout.

For a one-repetition disposable CDK validation, `scripts/coverage-expansion/lab.py`
can stage an assembled, inventoried release with `stage --bundle BUNDLE` and run
either `--cohort composites` (default) or `--cohort primitives --repetitions 1`.
Both cohorts use the ordinary experiment runner, health gates, and retry ledger.
Use the same `--stack`, `--outputs`, and temporary `--evidence` directory throughout;
run cohorts serially on each host and destroy the CDK stack afterwards.

### Network-profile replication

For more than 20 repetitions, the Windows launcher assigns each runtime a fresh
CDK machine for each consecutive block of up to 20. Two blocks can run concurrently.
The on-host socket exchange, default build and Sysmon attribution checks are the
same in every block. A 200-repetition study uses ten blocks for the three network
cases. This bounds the number of trials on an individual sensor. A validation
run observed a selected network alert with an unknown image and a zero process
GUID after repeated trials. That record could not identify the measured program.

Each raw capture and receipt uses its global repetition number. The first block's
bucket collects all block outputs. Each block records its EC2 instance IDs,
payload hash, repetition interval and missing exports. A receipt records
measurement validity and alert outcomes separately. Read `network-blocks/blocks.json`
and the per-repetition receipts together. The launcher stops completed block
hosts and removes the subsequent block stacks after verifying the transferred
measurement objects. The first network stack owns the combined bucket.
