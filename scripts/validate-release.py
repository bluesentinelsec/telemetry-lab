#!/usr/bin/env python3
"""Reject incomplete release bundles and write a verifiable file inventory."""
import argparse
import csv
import subprocess
import sys
import hashlib
import json
from pathlib import Path


def validate(root):
    manifest = json.loads((root / 'manifest.json').read_text())
    windows = manifest['os'] == 'windows'
    suffix = '.exe' if windows else ''
    required = ['tmon/tmon' + suffix, 'tap/tap' + suffix]
    for config in manifest['configs']:
        required += [f'ttp-primitives/{config}/{name}{suffix}' for name in manifest['primitives']]
    coverage = root / 'ttp-composite/coverage'
    if windows:
        candidates = json.loads((coverage / 'selection.json').read_text())['candidates']
        cases = [c['case_id'] for c in candidates]
        if manifest['composite_configs']:
            with (coverage / 'implementation-roster.csv').open(encoding='utf-8', newline='') as stream:
                roster = [r['implementation_rule_id'] for r in csv.DictReader(stream)]
            if (len(roster) != 56 or len(set(roster)) != 56 or len(set(cases)) != 56
                    or sorted(c['rule_id'] for c in candidates) != sorted(roster)
                    or sorted(manifest['composites']) != sorted(cases)):
                raise ValueError('Windows release differs from the approved 56-case implementation roster')
            required.extend('ttp-composite/coverage/' + file for file in
                            ('run-batch.ps1', 'run.ps1', 'qualification-profile.ps1', 'check_sensor.py'))
            subprocess.run([sys.executable, '-IB', '-c',
                            "import sys; sys.path.insert(0, sys.argv[1]); import run_native, analyze",
                            str(coverage.resolve())], check=True)
    else:
        cases = [c['id'] for c in json.loads((coverage / 'manifest.json').read_text())['cases']]
        cases += ['negative', 'fixture_prepare']
        required += ['ttp-composite/coverage/enablement.yaml', 'ttp-composite/coverage/lab-configuration.yaml']
        required += [f'ttp-composite/coverage/fixtures/{name}' for name in ('prepare.py','invoke.py','services.py','peer.py','detector_dns.py','gated_exec.py','npm_session.py')]
        required += [f'ttp-composite/coverage/falco-health-fix/{name}' for name in
                     ('install.sh', 'preserve-partial-enter.patch', 'regression.cpp')]
    for config in manifest['composite_configs']:
        prefix = f'ttp-composite/{config}'
        required += [f'{prefix}/coverage/{name}{suffix}' for name in cases]
        if windows:
            required.append(f'{prefix}/coverage/build-manifest.json')
            build = json.loads((root / required[-1]).read_text())
            on_disk = {p.stem for p in (root / prefix / 'coverage').glob('*.exe')}
            if sorted(p['case_id'] for p in build['programs']) != sorted(cases) or on_disk != set(cases):
                raise ValueError(f'{config}: executable or build manifest roster differs from the release')
            for program in build['programs']:
                # Program entries name standalone case executables.
                path = root / prefix / 'coverage' / (program['case_id'] + '.exe')
                if hashlib.sha256(path.read_bytes()).hexdigest() != program['sha256']:
                    raise ValueError(f'Build-manifest hash mismatch: {path}')
            for dll in build.get('dependent_dlls', []):
                path = root / prefix / 'coverage' / dll['name']
                if hashlib.sha256(path.read_bytes()).hexdigest() != dll['sha256']:
                    raise ValueError(f'Dependency hash mismatch: {path}')
    missing = [p for p in required if not (root / p).is_file() or not (root / p).stat().st_size]
    if missing:
        raise ValueError('Missing release files: ' + ', '.join(missing))
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file() and p.name != 'files.sha256.json'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    hashes = validate(args.bundle)
    target = args.bundle / 'files.sha256.json'
    if args.write:
        target.write_text(json.dumps(hashes, indent=2) + '\n')
    elif json.loads(target.read_text()) != hashes:
        raise SystemExit('Bundle differs from its file inventory')
    print(f'Validated {len(hashes)} files in {args.bundle.name}')
