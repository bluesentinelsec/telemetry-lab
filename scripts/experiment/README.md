# Experiment collection and replacement contract

For a complete, unattended run of both operating systems use `lab-environment/scripts/campaign.py`
([instructions](../../lab-environment/README.md#run-the-full-experiment-hands-off-campaign)).
It drives this runner on each host. The commands below remain available for targeted runs.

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

The launcher deploys one stack containing one Debian VM and one Windows VM. Use
`--repetitions 1` for the dry run. All five Windows profiles and all eight builds
reuse the same Windows instance. CDK installs the local fixtures. A SYSTEM
scheduled task (`TelemetryLab-Queue`, at boot and every 5 minutes) runs the
version-query profile under LocalSystem and starts the other profiles in the
administrator account's task; it also takes the reboots between builds. The campaign verifies the active Sysmon policy after each
switch and rotates the starting build in successive blocks of up to 20 repetitions.
The Linux host is available for the ordinary release runner. Run primitives on
the Windows host after the composite phases finish.

Each stack reserves its measurement hosts in regional SSM parameters under
`/telemetry-lab/measurement-host/`. Destroy the stack to release its reservations.
The `outputs.json` file identifies both instances and the private S3 bucket.
Raw evidence and accepted indexes are scoped by profile, build and repetition
under `studies/<WindowsStudyId>/profiles/<profile>/measurements/`. CDK derives the study ID from the payload and controller. Changing either starts a separate evidence series on the same instance. Each build block verifies its active Sysmon policy. The local process-query profile reuses a fixed executable path. When switching its build, the runner checkpoints and reboots the same VM to clear the prior build’s cached image hash before starting the next capture. For all three network cases the local listener waits three seconds after validating the challenge and before replying. This gives Sysmon a fixed observation window while the client is alive. The receipt records the actual interval.

On first boot the built-in Administrator registers its own passwordless Windows scheduled task. Subsequent boots start the same task. The launcher checks the account SID in both phase receipts, including the SYSTEM-only version query.

The two terminal receipts under
`studies/<WindowsStudyId>/campaign/status/<generation>/` must both meet their quota on the recorded
Windows instance. After repairing an incomplete collection, rerun the original
command with `--resume`. The launcher requests a fresh generation and reboots
the same Windows VM. Completed blocks and accepted trials are reused.

`--case NAME` and `--config NAME` select subsets in the host-local runner. Each
configuration receives the requested repetitions per case and mode. Linux also
has a standalone negative control per configuration.

## Warm-up before the Windows primitives

Windows checks every executable file against its application-compatibility database the
first time the file is started, and caches the answer. That first start loads `apphelp.dll`
into the new process and adds about 35 registry operations plus file and system-call
activity that later starts do not have. In the v0.7.1 campaign this made a host's first
measurement of a primitive up to 1.5 times as large as its second for five of the eight
builds, and with two repetitions per host half of all measurements were first starts.

Before the first measurement the runner therefore creates every primitive executable of
the plan as a suspended process and terminates it. No instruction of the program runs, so
the warm-up is not an execution of any primitive; Windows has only seen the file. It is
repeated on every start of the runner, including a resume. `provenance.json` records it
under `warm_up`.

Evidence, from one lab host (Windows Server 2025, the v0.7.1 Go static build):

| Condition | Events, first run | Events, second run |
|---|---|---|
| `empty`, no warm-up | 886 | 686 |
| `empty`, after flushing the cache (`rundll32 apphelp.dll,ShimFlushCache`) | 900 | 680 |
| a copy of `empty.exe` under a new name | 884 | 686 |
| `memory_allocate`, created suspended and terminated first | 855 | 858 |

Linux needs no warm-up: first and second runs agree within 0.3% for every build. The
Windows composites are measured by Sysmon, whose event counts did not differ between a
host's first and second repetition.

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
