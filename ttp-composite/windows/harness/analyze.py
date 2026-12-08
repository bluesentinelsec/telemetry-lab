#!/usr/bin/env python3
"""Join exact Hayabusa rule IDs to Sysmon records and measured process GUIDs."""
import argparse
import csv
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def as_list(value):
    if value is None:return []
    return value if isinstance(value,list) else [value]


def timestamp(value):
    parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def actor_guid(event):
    if event['event_id'] in (8,10):
        return next((v for k,v in event['fields'].items() if k.lower()=='sourceprocessguid'), None)
    return event['fields'].get('ProcessGuid')


# Values from the selected, pinned image-load rule.
COMPONENT_IMPHASHES = {
    'eed93054cb555f3de70eaa9787f32ebb', '5e0dbdec1fce52daae251a110b4f309d',
    'eadbccbb324829acb5f2bbe87e5549a8', '407ca0f7b523319d758a40d7c0193699',
    '281d618f4e6271e527e6386ea6f748de',
}


def fixture_evidence(attempt, events, guids):
    owned = [e for e in events if e['fields'].get('ProcessGuid') in guids]
    if attempt['case_id'] == 'component_image':
        hashes = set()
        for e in owned:
            fields = e['fields']
            if e['event_id'] != 7 or not fields.get('ImageLoaded', '').lower().endswith(r'\component-image-fixture.dll'):
                continue
            values = dict(item.split('=', 1) for item in fields.get('Hashes', '').upper().split(',') if '=' in item)
            if values.get('SHA256', '').lower() != attempt['module_sha256'].lower():
                continue
            if values.get('IMPHASH'):
                hashes.add(values['IMPHASH'].lower())
        detail = {'observed_module_imphashes': sorted(hashes)}
        if hashes and hashes.isdisjoint(COMPONENT_IMPHASHES):
            return 'prerequisite-unmet', detail
        if not hashes:
            return 'prerequisite-unverified', detail
        return None, detail
    if attempt['case_id'] == 'classes_marker':
        expected = attempt['requested_registry_path'].lower() + '\\' + attempt['value_name'].lower()
        suffix = expected.removeprefix('hkcr')
        paths = {e['fields'].get('TargetObject', '') for e in owned if e['event_id'] == 13}
        paths = sorted(p for p in paths if p.lower().endswith(suffix))
        detail = {'observed_registry_paths': paths}
        if paths and all(p.lower() != expected for p in paths):
            return 'namespace-mismatch', detail
        return None, detail
    return None, {}


def driver_load_record(attempt, events, start, end):
    """Event 6 has no initiating process GUID. Each attempt owns a fresh image path."""
    path = attempt.get('driver_path', '').casefold()
    digest = attempt.get('driver_sha256', '').upper()
    predicate = (path.endswith('\\systeminformer.sys') if attempt['case_id'] == 'driver_name'
                 else '\\temp\\' in path)
    if not path or len(digest) != 64 or predicate != (attempt['mode'] == 'active'):
        return None
    candidates = [e for e in events if e['event_id'] == 6 and
                  e['fields'].get('ImageLoaded', '').casefold() == path]
    if len(candidates) != 1:
        return None
    event = candidates[0]
    fields = event['fields']
    hashes = fields.get('Hashes', '').upper().split(',')
    # UtcTime is the observation time. EventLog publication may follow signature processing.
    if 'SHA256=' + digest not in hashes or not fields.get('UtcTime'):
        return None
    observed = timestamp(fields['UtcTime'])
    if start - timedelta(milliseconds=100) <= observed <= end + timedelta(seconds=1):
        return str(event['record_id'])
    return None


# The one event 20 that records this attempt's consumer. Sysmon sometimes logs the creation as
# a second event 19 instead, so no record is found and the attempt is rejected as
# attribution-incomplete. That is a sensor fault that a reboot clears; do not relax this join
# to work around it. See "Known sensor fault: misreported WMI events" in README.md.
def log_registration_records(attempt, events, start):
    name = attempt.get('consumer_name')
    destination = attempt.get('log_destination')
    checked = attempt.get('registration_checked_utc')
    if not (name and destination and checked):
        return set()
    records = set()
    for event in events:
        fields = event['fields']
        if event['event_id'] != 20 or fields.get('Operation') != 'Created' or fields.get('Type') != 'Log File':
            continue
        observed = fields.get('Destination', '').strip().strip('"').replace('\\\\', '\\')
        clock = fields.get('UtcTime')
        if (fields.get('Name', '').strip().strip('"') == name and observed.casefold() == destination.casefold()
                and clock and start - timedelta(milliseconds=100) <= timestamp(clock) <= timestamp(checked) + timedelta(seconds=1)):
            records.add(str(event['record_id']))
    return records


def marker_release_records(attempt, events, parent_guid):
    actor = attempt.get('fixture_actor', '').casefold()
    marker = attempt.get('marker_path', '').casefold()
    digest = attempt.get('fixture_sha256', '').upper()
    if not (actor and marker and digest and parent_guid):
        return set()
    children = {e['fields'].get('ProcessGuid') for e in events if e['event_id'] == 1
                and e['fields'].get('ParentProcessGuid') == parent_guid
                and e['fields'].get('Image', '').casefold() == actor}
    children.discard(None)
    if len(children) != 1:
        return set()
    records = set()
    for event in events:
        fields = event['fields']
        if (event['event_id'] in (23, 26) and fields.get('ProcessGuid') in children
                and fields.get('Image', '').casefold() == actor
                and fields.get('TargetFilename', '').casefold() == marker
                and 'SHA256=' + digest in fields.get('Hashes', '').upper().split(',')):
            records.add(str(event['record_id']))
    return records


def owned_child_thread_records(attempt, events, parent_guid, start, end):
    """Match a remote-thread event to the witnessed child and the case-specific source."""
    actor = attempt.get('fixture_actor', '').casefold()
    digest = attempt.get('fixture_sha256', '').upper()
    pid = str(attempt.get('fixture_pid', ''))
    if not (parent_guid and actor and digest and pid):
        return None, set(), set()
    children = [e['fields'].get('ProcessGuid') for e in events if e['event_id'] == 1
                and e['fields'].get('ParentProcessGuid') == parent_guid
                and str(e['fields'].get('ProcessId')) == pid
                and e['fields'].get('Image', '').casefold() == actor
                and 'SHA256=' + digest in e['fields'].get('Hashes', '').upper().split(',')]
    if len(children) != 1 or not children[0] or children[0] == '{00000000-0000-0000-0000-000000000000}':
        return None, set(), set()
    target, matched = set(), set()
    for event in events:
        f = event['fields']
        if (event['event_id'] != 8 or f.get('TargetProcessGuid') != children[0]
                or str(f.get('TargetProcessId')) != pid or f.get('TargetImage', '').casefold() != actor):
            continue
        target.add(str(event['record_id']))
        if not f.get('UtcTime') or not start - timedelta(milliseconds=100) <= timestamp(f['UtcTime']) <= end + timedelta(seconds=1):
            continue
        if attempt['case_id'] == 'debugger_attach':
            source_matches = (f.get('ProcessGuid') == parent_guid and
                              str(f.get('ProcessId')) == str(attempt['process']['pid']) and
                              f.get('SourceImage', '').casefold() == attempt['executable'].casefold())
        else:
            source_matches = (f.get('SourceImage', '').casefold() == r'c:\windows\system32\csrss.exe' and
                              f.get('StartFunction') == 'CtrlRoutine')
        if source_matches:
            matched.add(str(event['record_id']))
    return children[0], target, matched


def blocking_records(attempt, events, parent_guid):
    actor = attempt.get('fixture_actor', '').casefold()
    marker = attempt.get('marker_path', '').casefold()
    digest = attempt.get('fixture_sha256', '').upper()
    if not (actor and marker and digest and parent_guid):
        return set(), set()
    children = {e['fields']['ProcessGuid'] for e in events if e['event_id'] == 1
                and e['fields'].get('ParentProcessGuid') == parent_guid and e['fields'].get('ProcessGuid')
                and e['fields'].get('Image', '').casefold() == actor
                and 'SHA256=' + digest in e['fields'].get('Hashes', '').upper().split(',')}
    records = {str(e['record_id']) for e in events if e['event_id'] == 28
               and e['fields'].get('ProcessGuid') in children and e['fields'].get('Image', '').casefold() == actor
               and e['fields'].get('TargetFilename', '').casefold() == marker}
    return children, records


def evaluate(attempt, events, alerts, healthy=True, selected_rule_ids=None):
    # Sysmon 8/10 describe two processes. Attribute the operation only to its
    # source, never to a measured process that merely received access/a thread.
    events = [dict(e, fields={**e['fields'],
        'ProcessGuid': next((v for k,v in e['fields'].items() if k.lower()=='sourceprocessguid'), None),
        'ProcessId': next((v for k,v in e['fields'].items() if k.lower()=='sourceprocessid'), None)})
        if e['event_id'] in (8,10) else e for e in events]
    process = attempt.get('process') or {}
    if not all(process.get(key) for key in ('pid', 'start_utc', 'end_utc')) or not attempt.get('executable'):
        return dict(case_id=attempt['case_id'], runtime=attempt['runtime'], mode=attempt['mode'],
                    rule_id=attempt['rule_id'], valid=False, outcome='invalid', behavior_ok=False,
                    error=attempt.get('error', 'Missing process receipt'), process_start_matches=0,
                    matched_selected_rule_ids=[], ambiguous_record_ids=[], conflicting_guid_record_ids=[],
                    reused_owner_record_ids=[], unattributed_target_record_ids=[], process_guids=[],
                    target_record_ids=[], attributable_event_ids=[])
    start=timestamp(process['start_utc']);end=timestamp(process['end_utc'])
    starts=[e for e in events if e['event_id']==1
            and str(e['fields'].get('ProcessId'))==str(process['pid'])
            and e['fields'].get('Image','').lower()==attempt['executable'].lower()
            and start-timedelta(milliseconds=100)<=timestamp(e['time_utc'])<=end+timedelta(seconds=1)]
    staged_ok=('staged_sha256' not in attempt or attempt['staged_sha256']==attempt.get('sha256'))
    valid=healthy and attempt['behavior_ok'] and len(starts)==1 and staged_ok
    guids={e['fields'].get('ProcessGuid') for e in starts}
    guids.discard(None)
    # Include only descendants of the uniquely identified measured process.
    if len(starts)==1:
        changed=True
        while changed:
            before=set(guids)
            for e in events:
                if e['event_id']==1 and e['fields'].get('ParentProcessGuid') in guids:
                    guid=e['fields'].get('ProcessGuid')
                    if guid:guids.add(guid)
            changed=before!=guids
    attributable={str(e['record_id']) for e in events if e['fields'].get('ProcessGuid') in guids}
    driver_case = attempt['case_id'] in ('driver_temp', 'driver_name')
    driver_record = None
    if driver_case:
        driver_record = driver_load_record(attempt, events, start, end)
        if driver_record:
            attributable.add(driver_record)
    target_records = {driver_record} if driver_case else attributable
    wmi_log = attempt['case_id'] in ('wmi_log_text', 'wmi_log_encoded')
    if wmi_log:
        target_records = log_registration_records(attempt, events, start)
        if len(target_records) == 1:
            attributable.update(target_records)
    retained_marker = attempt['case_id'] == 'retained_marker'
    if retained_marker:
        parent = starts[0]['fields'].get('ProcessGuid') if len(starts) == 1 else None
        target_records = marker_release_records(attempt, events, parent)
    blocking = attempt['case_id'] == 'blocked_marker'
    if blocking:
        parent = starts[0]['fields'].get('ProcessGuid') if len(starts) == 1 else None
        vendor_children, target_records = blocking_records(attempt, events, parent)
    if attempt['case_id'] == 'scratch_read':
        target_records = {str(e['record_id']) for e in events if e['event_id'] == 9
                          and len(starts) == 1 and starts[0]['fields'].get('ProcessGuid')
                          and e['fields'].get('ProcessGuid') == starts[0]['fields']['ProcessGuid']
                          and str(e['fields'].get('ProcessId')) == str(process['pid'])
                          and attempt.get('scratch_device')
                          and e['fields'].get('Device', '').casefold() == attempt['scratch_device'].casefold()}
    if attempt['case_id'] == 'inherited_shell':
        parent = starts[0]['fields'].get('ProcessGuid') if len(starts) == 1 else None
        target_records = set()
        for event in events:
            fields = event['fields']
            if event['event_id'] != 1 or not parent or fields.get('ParentProcessGuid') != parent:
                continue
            image = fields.get('Image', '').casefold()
            command = fields.get('CommandLine', '').casefold()
            if image.endswith(r'\system32\cmd.exe') and command in (
                'cmd.exe /d /c ver', image + ' /d /c ver', '"' + image + '" /d /c ver',
            ):
                target_records.add(str(event['record_id']))
    child_thread_case = attempt['case_id'] in ('keepass_console', 'debugger_attach')
    if child_thread_case:
        parent = starts[0]['fields'].get('ProcessGuid') if len(starts) == 1 else None
        child_guid, child_events, target_records = owned_child_thread_records(attempt, events, parent, start, end)
        attributable.update(child_events)
        if attempt['case_id'] == 'debugger_attach':
            parent_hashes = starts[0]['fields'].get('Hashes', '').upper().split(',') if parent else []
            valid = valid and 'SHA256=' + attempt.get('executable_sha256', '').upper() in parent_hashes
    matches=[a for a in alerts if a.get('RuleID','').lower()==attempt['rule_id'].lower()
             and str(a.get('RecordID','')) in target_records]
    # A zero GUID is a loss of attribution, not proof that this program had no alert.
    # PID and event arrival within the bounded drain window only flag ambiguity;
    # they never award a positive result. EventData.UtcTime can precede process
    # creation in these asynchronous Sysmon network records.
    missing_guid={'',None,'{00000000-0000-0000-0000-000000000000}'}
    ambiguous={str(e['record_id']) for e in events
               if e['fields'].get('ProcessGuid') in missing_guid
               and str(e['fields'].get('ProcessId'))==str(process['pid'])
               and start-timedelta(seconds=1)<=timestamp(e['time_utc'])<=end+timedelta(seconds=30)}
    # Network and DNS records can arrive after process exit carrying a stale
    # nonzero GUID (including an old svchost GUID). Treat them as ambiguous,
    # not a detector miss. A positively observed later process start can prove
    # legitimate PID reuse; event arrival time alone cannot do so.
    def later_pid_reuse(event):
        return any(e['event_id']==1
                   and e['fields'].get('ProcessGuid')==event['fields'].get('ProcessGuid')
                   and str(e['fields'].get('ProcessId'))==str(process['pid'])
                   and end<timestamp(e['time_utc'])<=timestamp(event['time_utc'])
                   for e in events)
    conflicting={str(e['record_id']) for e in events
                 if e['event_id'] in (3,8,10,22) and e['fields'].get('ProcessGuid') not in guids|missing_guid
                 and str(e['fields'].get('ProcessId'))==str(process['pid'])
                 and start-timedelta(seconds=1)<=timestamp(e['time_utc'])<=end+timedelta(seconds=30)
                 and not later_pid_reuse(e)}
    # A stale GUID can also equal this *earlier* probe's GUID after its PID has
    # been reused. Do not award that delayed network/DNS event to the old probe:
    # an intervening observed process start makes its ownership ambiguous even
    # when the GUID string matches. This applies equally to active and control
    # outcomes and never depends on whether the event produced an alert.
    owned_starts={e['fields'].get('ProcessGuid'):e for e in events
                  if e['event_id']==1 and e['fields'].get('ProcessGuid') in guids}
    def owner_pid_reused(event):
        owner=owned_starts.get(event['fields'].get('ProcessGuid'))
        if not owner:return False
        pid=owner['fields'].get('ProcessId')
        if pid is None:return False
        return any(e['event_id']==1 and str(e['fields'].get('ProcessId'))==str(pid)
                   and e['fields'].get('ProcessGuid')!=owner['fields'].get('ProcessGuid')
                   and timestamp(owner['time_utc'])<timestamp(e['time_utc'])<=timestamp(event['time_utc'])
                   for e in events)
    reused_owner={str(e['record_id']) for e in events if e['event_id'] in (3,8,10,22)
                  and e['fields'].get('ProcessGuid') in guids and owner_pid_reused(e)}
    ambiguous |= conflicting | reused_owner
    ambiguous_alerts=[a for a in alerts if a.get('RuleID','').lower()==attempt['rule_id'].lower()
                      and str(a.get('RecordID','')) in ambiguous]
    control_matches=[a for a in alerts if a.get('RuleID','').lower() in (selected_rule_ids or {attempt['rule_id'].lower()})
                     and str(a.get('RecordID','')) in attributable]
    fired=bool(control_matches if attempt['mode']=='control' else matches)
    outcome=('invalid' if not valid else 'control-failed' if attempt['mode']=='control' and fired
             else 'control-pass' if attempt['mode']=='control' else 'alert' if fired else 'valid-miss')
    if valid and ambiguous:
        valid=False;outcome='attribution-incomplete'
    # The version query inherits the measured program's token. Use its uniquely
    # attributed start record to check the required context independently of an alert.
    if valid and attempt['case_id'] == 'inherited_shell' and attempt['mode'] == 'active':
        fields = starts[0]['fields']
        user = fields.get('User', '').upper()
        logon = fields.get('LogonId', '').lower()
        if not logon or not user:
            valid, outcome = False, 'prerequisite-unverified'
        elif logon != '0x3e7' or not any(name in user for name in ('AUTHORI', 'AUTORI')):
            valid, outcome = False, 'prerequisite-unmet'
    detail = {}
    if child_thread_case:
        if attempt['case_id'] == 'keepass_console':
            detail.update(console_child_guid=child_guid, console_target_records=sorted(child_events),
                          console_broker_records=sorted(target_records))
        else:
            detail.update(worker_child_guid=child_guid, worker_target_records=sorted(child_events),
                          debugger_records=sorted(target_records))
        if valid and (not child_guid or (attempt['mode'] == 'active' and not target_records)):
            valid, outcome = False, 'attribution-incomplete'
        if valid and attempt['case_id'] == 'keepass_console' and attempt['mode'] == 'active' and len(target_records) != 1:
            valid, outcome = False, 'attribution-incomplete'
    if blocking:
        detail['blocking_records'] = sorted(target_records)
        if valid and (len(vendor_children) != 1 or (attempt['mode'] == 'active' and not target_records)):
            valid, outcome = False, 'prerequisite-unverified'
    if retained_marker:
        detail['marker_release_records'] = sorted(target_records)
        if valid and not target_records:
            valid, outcome = False, 'prerequisite-unverified'
    if wmi_log:
        detail['consumer_record_ids'] = sorted(target_records)
        if valid and len(target_records) != 1:
            valid, outcome = False, 'attribution-incomplete'
    if attempt['case_id'] == 'scratch_read':
        detail['scratch_record_ids'] = sorted(target_records)
        if valid and attempt['mode'] == 'active' and not target_records:
            valid, outcome = False, 'prerequisite-unverified'
    if driver_case:
        detail['driver_record_id'] = driver_record
        if valid and not driver_record:
            valid, outcome = False, 'attribution-incomplete'
    if valid and attempt['mode'] == 'active' and attempt['case_id'] in ('component_image', 'classes_marker'):
        unavailable, detail = fixture_evidence(attempt, events, guids)
        if unavailable:
            valid, outcome = False, unavailable
    return dict(case_id=attempt['case_id'],runtime=attempt['runtime'],mode=attempt['mode'],
                rule_id=attempt['rule_id'],valid=valid,outcome=outcome,**detail,
                behavior_ok=attempt['behavior_ok'],process_start_matches=len(starts),
                matched_selected_rule_ids=sorted({a['RuleID'] for a in control_matches}),
                ambiguous_record_ids=sorted(ambiguous),conflicting_guid_record_ids=sorted(conflicting),reused_owner_record_ids=sorted(reused_owner),unattributed_target_record_ids=sorted({a['RecordID'] for a in ambiguous_alerts}),
                process_guids=sorted(guids),target_record_ids=sorted({a['RecordID'] for a in matches}),
                attributable_event_ids=sorted({e['event_id'] for e in events if str(e['record_id']) in attributable}))


def planned_slots(directory, plan):
    expected=({(s['case_id'],s['mode']) for s in plan['slots']} if 'slots' in plan else
              {(c,m) for c in plan['cases'] for m in plan.get('modes', ('active','control'))})
    if plan.get('prior_attempts_sha256'):
        raw=(directory/'prior-attempts.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=plan['prior_attempts_sha256']:
            raise ValueError('Prior-attempt evidence digest mismatch')
        prior=as_list(json.loads(raw.decode('utf-8-sig')))
        keys={(a['case_id'],a['mode']) for a in prior}
        if len(keys)!=len(prior) or not keys<=expected:
            raise ValueError('Invalid or duplicate prior-attempt identity')
        expected-=keys
    if len(expected)!=plan['expected_attempts']:
        raise ValueError('Planned attempt count does not match explicit remaining slots')
    return expected


def analyze(directory, write_result=True):
    attempts=as_list(read_json(directory/'attempts.json')) if (directory/'attempts.json').exists() else []
    events=as_list(read_json(directory/'events.json'))
    health=read_json(directory/'health.json')
    with (directory/'alerts.csv').open(encoding='utf-8-sig',newline='') as f:alerts=list(csv.DictReader(f))
    plan=read_json(directory/'run-plan.json')
    complete=(len(attempts)==plan['expected_attempts'] and {(a['case_id'],a['mode']) for a in attempts}==planned_slots(directory,plan))
    detector_ok=(directory/'detector-exit.txt').read_text().strip()=='0'
    healthy=(complete and not (directory/'execution-error.txt').exists() and detector_ok and not health['log_overwritten'] and health['sysmon_service']=='Running'
             and not as_list(health['error_events']))
    catalog=read_json(Path(__file__).with_name('selection.json'))
    selected={c['rule_id'].lower() for c in catalog['candidates']}
    rows=[evaluate(a,events,alerts,healthy,selected) for a in attempts]
    rules={c['rule_id']:c for c in catalog['candidates']}
    for row in rows:
        rule=rules[row['rule_id']]
        row['rule_authors']=rule.get('authors','')
        row['rule_source_url']=rule.get('source_url','')
    result=dict(healthy=healthy,complete=complete,expected_attempts=plan['expected_attempts'],recorded_attempts=len(attempts),attempts=rows,
                counts={key:sum(r['outcome']==key for r in rows) for key in ['alert','valid-miss','control-pass','control-failed','attribution-incomplete','prerequisite-unmet','prerequisite-unverified','namespace-mismatch','invalid']})
    if write_result:(directory/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['counts']))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path)
    args=parser.parse_args();result=analyze(args.directory)
    # Qualification requires target alerts; valid misses are still retained as data.
    raise SystemExit(0 if result['healthy'] and result['attempts'] and all(r['outcome'] in ('alert','control-pass') for r in result['attempts']) else 1)
