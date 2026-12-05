#!/usr/bin/env python3
"""Summarize a host's campaign queue from the experiment runner's durable ledgers.

Used on both lab hosts (Debian system Python, Windows embedded Python) to publish a
heartbeat and the final done receipt. It only reads files the runner already writes:
plan.json, attempts.jsonl, accepted.jsonl and summary.json per cohort.

    campaign_status.py OS ROOT PHASE [--cohorts primitives composites] [--extra JSON_FILE]
"""
import argparse
import datetime
import json
import os
from pathlib import Path


def count_lines(path):
    try:
        with open(path, 'rb') as stream:
            return sum(1 for line in stream if line.strip())
    except OSError:
        return 0


def planned_runs(output):
    """Read only the header of the (large) plan without loading every slot."""
    plan = output / 'plan.json'
    if not plan.exists():
        return None
    with plan.open(encoding='utf-8') as stream:
        head = stream.read(4096)
    marker = '"planned_runs":'
    if marker in head:
        tail = head.split(marker, 1)[1].lstrip()
        digits = ''.join(ch for ch in tail[:20] if ch.isdigit() or ch == '-')
        try:
            return int(digits)
        except ValueError:
            pass
    return json.loads(plan.read_text(encoding='utf-8'))['planned_runs']


def cohort_state(root, cohort):
    output = root / 'evidence' / cohort
    state_dir = root / 'state'
    row = dict(cohort=cohort, state='pending', planned=planned_runs(output), accepted=0, attempts=0,
               suspect=0, unresolved=None, complete=False, aborted=None, passes=0)
    passes = sorted(state_dir.glob(f'{cohort}.pass-*')) if state_dir.exists() else []
    row['passes'] = len(passes)
    if row['planned'] is None:
        return row
    row['state'] = 'running'
    row['attempts'] = count_lines(output / 'attempts.jsonl')
    row['accepted'] = count_lines(output / 'accepted.jsonl')
    row['suspect'] = row['attempts'] - row['accepted']
    summary_path = output / 'summary.json'
    finished = (state_dir / f'{cohort}.done').exists()
    if summary_path.exists() and finished:
        summary = json.loads(summary_path.read_text(encoding='utf-8'))
        row.update(accepted=summary['accepted'], attempts=summary['total_attempts'], suspect=summary['suspect'],
                   unresolved=len(summary['unresolved']), complete=bool(summary['complete']),
                   aborted=summary['aborted'], retries=summary['retries'])
        row['state'] = 'complete' if row['complete'] else ('aborted' if row['aborted'] else 'incomplete')
    return row


def build(os_name, root, phase, cohorts, extra=None):
    root = Path(root)
    rows = {c: cohort_state(root, c) for c in cohorts}
    started = root / 'state' / 'started'
    report = dict(os=os_name, phase=phase,
                  updated=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
                  started=started.read_text(encoding='utf-8').strip() if started.exists() else None,
                  cohorts=rows, complete=all(r['complete'] for r in rows.values()))
    error = root / 'state' / 'error'
    if error.exists():
        report['error'] = error.read_text(encoding='utf-8', errors='replace').strip()[-2000:]
    if extra:
        report.update(json.loads(Path(extra).read_text(encoding='utf-8-sig')))
        report['complete'] = report['complete'] and report.get('extra_complete', True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('os', choices=('linux', 'windows'))
    parser.add_argument('root')
    parser.add_argument('phase')
    parser.add_argument('--cohorts', nargs='+', default=['primitives', 'composites'])
    parser.add_argument('--extra', help='JSON object merged into the report (for example Windows composite receipts)')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    report = build(args.os, args.root, args.phase, args.cohorts, args.extra)
    tmp = args.output + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    os.replace(tmp, args.output)


if __name__ == '__main__':
    main()
