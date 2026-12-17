# Campaign analysis

The analysis host reads one verified campaign from S3. It generates a descriptive PDF,
figures and structured results. Only the summaries need to leave AWS. Run
`campaign.py verify` first and keep the campaign's local state file.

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

## Stages

| Stage | Input | Output |
|---|---|---|
| `measure.py` | campaign archive in S3 | one row per accepted run: `lp`, `lc`, `wp`, `wc` (Linux or Windows, primitives or composites) |
| `mechanisms.py` | Sysmon captures from a few sampled Windows hosts | `mechanisms.json`: the fields a build-dependent rule reads, per build |
| `analyze.py` | the per-run rows | `facts.json` and `fig.pkl` |
| `figs.py` | `facts.json`, `fig.pkl` | seven figures |
| `paper.py` | `facts.json`, `mechanisms.json`, figures | `paper.pdf` with the campaign identity, measurements and provenance |

The measurement directory includes the original `campaign.json` and `index.json`.
Analysis checks the requested ID, verification status, planned and accepted
counts, host assignments and unique measurement slots. A partial host filter
can help diagnose a reader problem but cannot produce a complete report.

## Interpreting smaller runs

- Repetitions are numbered locally on each host. Comparisons of the first
  two repetitions include only hosts with both. ICC requires at least two
  such hosts and nonzero variation.
- A single host cannot supply an independent host for the build classifier.
  A single observation per cell cannot estimate repeatability. Unavailable
  statistics appear as `null` in the facts and a dash in report tables.
- Kruskal–Wallis summaries skip constant cases and cells with fewer than
  five runs per build. Chi-square results require expected counts of at
  least five in every cell. These are exploratory summaries. Repeated runs
  on a host can be correlated.
- The detection chart compares active target alert counts. Equal alert
  counts can include misses. Inspect the underlying evidence before
  attributing a difference to a runtime. Sampled mechanisms are separate
  from complete campaign totals.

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
python3 -m pip install numpy scipy matplotlib reportlab pypdf
python3 -m unittest discover -s scripts/analysis -p 'test_*.py'
```

The suite builds small archives and synthetic campaigns, renders figures,
and checks the generated PDFs against the input campaigns.
