# Campaign analysis

Turns a campaign archive into the numbers, figures and paper for one data set. Every claim comes from
the campaign being analyzed: `facts.json` holds each number the paper cites and `mechanisms.json` holds
the evidence for each statement about why a rule's outcome differs. Nothing is carried over from another
campaign.

The raw evidence never leaves AWS. The analysis runs on a short-lived host next to the archive and only
the summaries (facts, figures, the paper) are downloaded.

## Run it

```
python3 scripts/analysis/analysis_host.py up    --campaign <id>   # role, NAT subnet, instance (about 5 minutes)
python3 scripts/analysis/analysis_host.py run   --campaign <id>   # measure, mechanisms, analyze, figures, paper
python3 scripts/analysis/analysis_host.py fetch --campaign <id>   # summaries to ~/telemetry-lab-campaigns/<id>/report
python3 scripts/analysis/analysis_host.py down  --campaign <id>   # delete everything `up` created
```

`--campaign` defaults to the latest campaign started by `lab-environment/scripts/campaign.py`. Results are
written under `<campaign prefix>/analysis/` in the archive bucket, with the code that produced them under
`analysis/code/`. `run --skip-measure` reuses the per-run rows already on the host. `exec -- <command>`
runs one shell command on the host.

The 200-repetition campaign takes about 6 minutes to measure on the default `c7i.8xlarge` and under
5 minutes for the remaining stages.

## Stages

| Stage | Input | Output |
|---|---|---|
| `measure.py` | campaign archive in S3 | one row per accepted run: `lp`, `lc`, `wp`, `wc` (Linux or Windows, primitives or composites) |
| `mechanisms.py` | Sysmon captures from a few sampled Windows hosts | `mechanisms.json`: the fields a build-dependent rule reads, per build |
| `analyze.py` | the per-run rows | `facts.json` and `fig.pkl` |
| `figs.py` | `facts.json`, `fig.pkl` | seven figures |
| `paper.py` | `facts.json`, `mechanisms.json`, figures | the paper for campaign 20261208T173458Z-v0-8-0 (v0.8.0) |

`measure.py`, `analyze.py` and `figs.py` take the repetition and host counts from the data. `paper.py` is
the prose for one campaign: it reads every number from that campaign's facts, but its text names the rules
that differed in that campaign and must be reviewed before it is reused for another.

## What the measurement does

- Linux primitives: counts kernel events per run from `telemetry.jsonl` by syscall category, with bytes,
  teardown events and the event-name histogram.
- Linux composites: reads each run's recorded outcome and alerts. For the container-launch rules, Falco
  attributes the alert to the container the program launched. Since v0.8.0 the harness reads the launched
  containers as each run ends and records the alert; in older campaigns it could record a miss, so the
  reader still re-scores any recorded miss of those rules from the batch's Falco journal and keeps both
  the recorded and re-scored result.
- Windows primitives: counts ETW kernel events per run by kind.
- Windows composites: attributes Sysmon events to the measured program by process GUID and counts them by
  event ID, with the records and alerts the target rule matched. The `local` and `blocking` profiles keep
  outcomes only.

Linux composites keep Falco alerts but no syscall trace, so this analysis can show that a Linux rule's
outcome differs by build but not why.

## Tests

```
python3 -m unittest discover -s scripts/analysis -p 'test_*.py'
```

The tests build small archives and synthetic per-run rows; they need `numpy` and `scipy`, and render the
figures when `matplotlib` is installed.
