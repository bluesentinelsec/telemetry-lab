"""Bind analysis rows to the archived campaign plan and verification receipts."""
from collections import Counter, defaultdict
import hashlib
import json


def validate(directory, cohorts, campaign_id=None):
    manifest = (directory / 'campaign.json').read_bytes()
    plan = json.loads(manifest)
    index = json.loads((directory / 'index.json').read_bytes())
    if not index['complete'] or index.get('problems'):
        raise ValueError('Campaign verification failed')
    if campaign_id is not None and plan['id'] != campaign_id:
        raise ValueError('Measured campaign differs from requested campaign')
    for field in ('id', 'expected', 'repetitions'):
        if plan[field] != index[field]:
            raise ValueError(f'Campaign and index disagree on {field}')

    for platform, groups in cohorts.items():
        hosts = {h['id']: h['repetitions'] for h in plan['hosts'][platform]}
        verified = index['hosts'][platform]
        if (hosts != {h['id']: h['repetitions'] for h in verified} or
                sum(hosts.values()) != plan['repetitions'] or
                len(hosts) != len(verified) or not all(h['complete'] for h in verified)):
            raise ValueError(f'{platform} host plan differs from verified hosts')
        for name, rows in groups.items():
            counts = Counter(r['host'] for r in rows)
            expected = {h['id']: h['accepted'][name] for h in verified}
            if counts != expected or len(rows) != plan['expected'][platform][name]:
                raise ValueError(f'{platform} {name} row counts differ from receipts or plan')
            # A missing run and a duplicate can cancel out in the totals.
            cells = defaultdict(set)
            for r in rows:
                key = (r.get('profile'), r['case'], r.get('config', r.get('build')), r.get('mode'))
                slot = (r['host'], r['rep'])
                if not 1 <= r['rep'] <= hosts[r['host']] or slot in cells[key]:
                    raise ValueError(f'Invalid or duplicate {platform} {name} slot {slot} for {key}')
                cells[key].add(slot)
            if any(len(slots) != plan['repetitions'] for slots in cells.values()):
                raise ValueError(f'Incomplete {platform} {name} measurement cells')

    return dict(id=plan['id'], created=plan['created'], verified=index['verified'],
                seed=plan['seed'], source=plan['source'], controller_commit=plan['controller_commit'],
                versions={os: plan[f'{os}_version'] for os in cohorts},
                bundle_sha256={os: plan[os]['sha256'] for os in cohorts},
                manifest_sha256=hashlib.sha256(manifest).hexdigest(),
                expected=plan['expected'], repetitions=plan['repetitions'])
