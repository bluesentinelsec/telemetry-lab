"""Select the latest component runs for releases and --from-ci campaigns."""
import argparse
import json
import re
import subprocess
import time
from pathlib import Path

WORKFLOWS = ('build-c', 'build-cpp', 'build-go', 'build-rust', 'build-composites',
             'windows-native', 'build-tmon', 'build-tmon-windows', 'build-tap')


def parse_pins(value):
    pins = {}
    for item in value.split(',') if value.strip() else ():
        name, _, ref = item.strip().partition('=')
        if name not in WORKFLOWS or not re.fullmatch(r'[0-9a-fA-F]{40}|[1-9][0-9]{0,18}', ref):
            raise SystemExit(f'Invalid build override {item!r}. Use workflow=RUN_ID or workflow=FULL_SHA.')
        if name in pins:
            raise SystemExit(f'Duplicate build override for {name}')
        pins[name] = ref.lower()
    return pins


def latest(repo, workflow, branch, commit=None):
    cmd = ['gh', 'run', 'list', '-R', repo, '--workflow', workflow + '.yml',
           '--branch', branch, '--limit', '1', '--json', 'databaseId']
    if commit:
        cmd.extend(['--commit', commit])
    rows = json.loads(subprocess.check_output(cmd))
    return rows[0]['databaseId'] if rows else None


def select_runs(repo, branch, pins):
    """Freeze the selection before waiting. Only absent feature workflows use main."""
    runs = {}
    for workflow in WORKFLOWS:
        ref = pins.get(workflow)
        if ref and len(ref) != 40:
            runs[workflow] = int(ref)
            continue
        rid = latest(repo, workflow, branch, ref)
        if not rid and branch != 'main' and not ref:
            rid = latest(repo, workflow, 'main')
        if not rid:
            raise SystemExit(f'No {workflow} run for {branch}' + (f' at {ref}' if ref else ''))
        runs[workflow] = rid
    return runs


def download_components(repo, destination, branch='main', pins=None):
    runs = select_runs(repo, branch, pins or {})
    branches = {}
    for workflow, rid in runs.items():
        url = f'repos/{repo}/actions/runs/{rid}'
        label = f'{workflow} run {rid}'
        deadline = time.monotonic() + 7200
        print(f'Checking {label}', flush=True)
        while True:
            run = json.loads(subprocess.check_output(['gh', 'api', url]))
            source = run['head_branch']
            if (run['path'] != f'.github/workflows/{workflow}.yml'
                    or (run.get('head_repository') or {}).get('full_name', '').lower() != repo.lower()
                    or source not in (branch, 'main')
                    or (source == 'main' and run['event'] not in ('push', 'workflow_dispatch'))):
                raise SystemExit(f'{label} does not match the requested workflow, repository or branch')
            if run['status'] == 'completed':
                break
            if time.monotonic() >= deadline:
                raise SystemExit(f'Timed out waiting for {label} ({run["status"]})')
            time.sleep(15)
        if run['conclusion'] != 'success':
            raise SystemExit(f'{label} ended with {run["conclusion"]}: {run["html_url"]}')
        branches[workflow] = source
        artifacts = json.loads(subprocess.check_output(['gh', 'api', url + '/artifacts?per_page=100']))
        if (not artifacts['total_count'] or len(artifacts['artifacts']) != artifacts['total_count']
                or any(a['expired'] for a in artifacts['artifacts'])):
            raise SystemExit(f'{label} has missing or expired artifacts. Rebuild {workflow}.yml on {source}.')
        print(f'Downloading {label} from {source} at {run["head_sha"]}', flush=True)
        subprocess.run(['gh', 'run', 'download', str(rid), '-R', repo, '-D', str(destination)], check=True)
    return runs, branches


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo')
    parser.add_argument('destination', type=Path)
    parser.add_argument('--builds', default='', type=parse_pins)
    args = parser.parse_args()
    download_components(args.repo, args.destination, pins=args.builds)
