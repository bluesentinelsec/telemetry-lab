"""Evidence for why a Windows rule's outcome depends on the build, read from the campaign's own Sysmon captures.

For each named rule this samples captures from a few hosts and records, per build, the fields the rule reads:
the process-creation command lines of the measured program (rules that match on command lines) and the modules
named in the rule's alerts (rules that match on image loads). It records observations only; it does not interpret
the rule. Linux composites keep Falco alerts but no syscall trace, so Linux mechanisms cannot be shown this way.

usage: mechanisms.py <campaign s3 uri> <out dir> [hosts to sample, default 3]
Writes <out>/mechanisms.json.
"""
import collections as co
import csv
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import measure

# case whose target rule differs by build -> the profile it runs in
COMMAND_LINE_CASES = {'local_identity': 'standard'}
# rules that alert on runs they were not the target of, by title
MODULE_RULES = ['Potential Wazuh Security Platform DLL Sideloading']
GUID = re.compile(r'[{}]')


def captures(host, profile, tmp):
    """Yield (repetition, capture directory) for each capture of one profile on one host."""
    for key in sorted(k for k in measure.keys(f'{measure.PFX}/{host["path"]}/composites/') if k.endswith('/raw.tar.gz') and f'/profiles/{profile}/' in k):
        rep = int(re.search(r'/rep-(\d+)/', key).group(1))
        d = f'{tmp}/w'
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        measure.fetch(key, f'{tmp}/w.tgz')
        subprocess.run(['tar', 'xzf', f'{tmp}/w.tgz', '-C', d, '--wildcards', '*/qualification.json', '*/events.json', '*/alerts.csv'], capture_output=True)
        for cap in sorted(glob.glob(f'{d}/**/capture-*', recursive=True), key=measure.capnum):
            if os.path.exists(cap + '/qualification.json') and os.path.exists(cap + '/events.json'):
                yield rep, cap


def observe(cap, lines, modules, titles):
    q = json.load(open(cap + '/qualification.json', encoding='utf-8-sig'))
    events = json.load(open(cap + '/events.json', encoding='utf-8-sig'))
    by_record = {str(e['record_id']): e for e in events}
    owner = {}
    for at in q.get('attempts') or []:
        if not at.get('valid'):
            continue
        for g in at.get('process_guids') or []:
            owner[GUID.sub('', g).upper()] = at
        if at['case_id'] in COMMAND_LINE_CASES and at['mode'] == 'active':
            guids = {GUID.sub('', g).upper() for g in at.get('process_guids') or []}
            for e in events:
                f = e['fields']
                if e['event_id'] == 1 and GUID.sub('', f.get('ProcessGuid', '')).upper() in guids:
                    command = re.sub(r'TelemetryLab-[0-9a-f-]{36}', 'TelemetryLab-<id>', f.get('CommandLine', ''))
                    image = f.get('Image', '').split('\\')[-1]
                    lines[at['case_id']][at['runtime']][(at['outcome'], image, command)] += 1
    if os.path.exists(cap + '/alerts.csv'):
        for alert in csv.DictReader(open(cap + '/alerts.csv', encoding='utf-8-sig')):
            if alert['RuleTitle'] not in MODULE_RULES:
                continue
            e = by_record.get(str(alert['RecordID']))
            if not e:
                continue
            at = owner.get(GUID.sub('', e['fields'].get('ProcessGuid', '')).upper())
            if at:
                titles[alert['RuleTitle']] = alert.get('RuleFile', '')
                modules[alert['RuleTitle']][at['runtime']][(at['mode'], e['fields'].get('ImageLoaded', '').split('\\')[-1].lower(), e['fields'].get('Signed', ''), e['fields'].get('Signature', ''))] += 1


def main():
    uri, out, sample = sys.argv[1].rstrip('/'), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 3
    measure.configure(uri, out)
    out.mkdir(parents=True, exist_ok=True)
    index = json.loads(measure.sh('aws', 's3', 'cp', f'{uri}/index.json', '-'))
    hosts = index['hosts']['windows'][:sample]
    lines = co.defaultdict(lambda: co.defaultdict(co.Counter))
    modules = co.defaultdict(lambda: co.defaultdict(co.Counter))
    titles = {}
    tmp = tempfile.mkdtemp(dir=measure.TMP if os.path.isdir(measure.TMP) else None)
    try:
        for host in hosts:
            for _, cap in captures(host, 'standard', tmp):
                observe(cap, lines, modules, titles)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    facts = dict(
        campaign_id=index['id'], sampled_hosts=[h['id'] for h in hosts],
        command_lines={case: {build: [dict(outcome=o, image=i, command_line=c, runs=n) for (o, i, c), n in counter.most_common(6)] for build, counter in sorted(builds.items())}
                       for case, builds in lines.items()},
        alert_modules={rule: dict(rule_file=titles.get(rule), by_build={build: [dict(mode=m, module=mod, signed=s, signature=sig, alerts=n) for (m, mod, s, sig), n in counter.most_common(8)]
                                                                        for build, counter in sorted(builds.items())}) for rule, builds in modules.items()})
    (out / 'mechanisms.json').write_text(json.dumps(facts, indent=1))
    print('mechanisms written:', out / 'mechanisms.json')


if __name__ == '__main__':
    main()
