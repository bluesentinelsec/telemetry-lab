import copy
import unittest
import json
import hashlib
import tempfile
import subprocess
import sys
from pathlib import Path
from analyze import evaluate, analyze, planned_slots

class ResumptionPlanTests(unittest.TestCase):
    def test_explicit_slots_and_single_mode_survive_integration(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            self.assertEqual(planned_slots(p,dict(cases=['a','b'],modes=['active'],expected_attempts=2)),
                             {('a','active'),('b','active')})
            raw=json.dumps([dict(case_id='a',mode='control')]).encode()
            (p/'prior-attempts.json').write_bytes(raw)
            plan=dict(cases=['a','b'],slots=[dict(case_id='a',mode='control'),dict(case_id='b',mode='active')],
                      expected_attempts=1,prior_attempts_sha256=hashlib.sha256(raw).hexdigest())
            self.assertEqual(planned_slots(p,plan),{('b','active')})

    def test_only_unexecuted_modes_remain(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);raw=json.dumps([dict(case_id='a',mode='active',valid=False)]).encode()
            (p/'prior-attempts.json').write_bytes(raw)
            plan=dict(cases=['a','b'],expected_attempts=3,prior_attempts_sha256=hashlib.sha256(raw).hexdigest())
            self.assertEqual(planned_slots(p,plan),{('a','control'),('b','active'),('b','control')})
            (p/'prior-attempts.json').write_text('[]')
            with self.assertRaisesRegex(ValueError,'digest mismatch'):planned_slots(p,plan)
    def test_duplicates_and_invented_prior_slots_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for prior in [[dict(case_id='a',mode='active')]*2,[dict(case_id='other',mode='active')]]:
                raw=json.dumps(prior).encode();(p/'prior-attempts.json').write_bytes(raw)
                with self.assertRaisesRegex(ValueError,'prior-attempt identity'):
                    planned_slots(p,dict(cases=['a'],expected_attempts=1,prior_attempts_sha256=hashlib.sha256(raw).hexdigest()))

class AttributionTests(unittest.TestCase):
    def setUp(self):
        self.attempt=dict(case_id='case',mode='active',runtime='ucrt',rule_id='target',executable=r'C:\lab\probe.exe',behavior_ok=True,process=dict(pid=100,start_utc='2026-09-22T12:00:00Z',end_utc='2026-09-22T12:00:01Z'))
        self.events=[dict(record_id=1,event_id=1,time_utc='2026-09-22T12:00:00.100Z',fields=dict(ProcessId='100',Image=r'C:\lab\probe.exe',ProcessGuid='probe')),dict(record_id=2,event_id=3,time_utc='2026-09-22T12:00:00.500Z',fields=dict(ProcessGuid='probe'))]
    def test_exact_id_and_process_required(self):
        self.assertEqual(evaluate(self.attempt,self.events,[dict(RuleID='other',RecordID='2')])['outcome'],'valid-miss')
        self.assertEqual(evaluate(self.attempt,self.events,[dict(RuleID='target',RecordID='999')])['outcome'],'valid-miss')
        self.assertEqual(evaluate(self.attempt,self.events,[dict(RuleID='target',RecordID='2')])['outcome'],'alert')
    def test_helper_or_cleanup_alert_not_attributed(self):
        events=self.events+[dict(record_id=3,event_id=3,time_utc='2026-09-22T12:00:00Z',fields=dict(ProcessGuid='harness'))]
        self.assertEqual(evaluate(self.attempt,events,[dict(RuleID='target',RecordID='3')])['outcome'],'valid-miss')
    def test_descendant_supported(self):
        events=self.events+[dict(record_id=3,event_id=1,time_utc='2026-09-22T12:00:00.700Z',fields=dict(ProcessGuid='child',ParentProcessGuid='probe'))]
        self.assertEqual(evaluate(self.attempt,events,[dict(RuleID='target',RecordID='3')])['outcome'],'alert')
    def test_bad_behavior_or_capture_not_a_miss(self):
        self.assertEqual(evaluate(self.attempt,self.events,[],False)['outcome'],'invalid')
        self.attempt['behavior_ok']=False
        self.assertEqual(evaluate(self.attempt,self.events,[])['outcome'],'invalid')
    def test_cross_process_events_require_source_ownership(self):
        for event_id in (8,10):
            for spelling in ('SourceProcessGuid','SourceProcessGUID'):
                events=copy.deepcopy(self.events)
                events[1]['event_id']=event_id
                events[1]['fields']={spelling:'probe','SourceProcessId':'100','TargetProcessGuid':'other'}
                self.assertEqual(evaluate(self.attempt,events,[dict(RuleID='target',RecordID='2')])['outcome'],'alert')
                events[1]['fields']={spelling:'other','SourceProcessId':'200','TargetProcessGuid':'probe','TargetProcessId':'100'}
                self.assertEqual(evaluate(self.attempt,events,[dict(RuleID='target',RecordID='2')])['outcome'],'valid-miss')
                events[1]['fields']={spelling:'{00000000-0000-0000-0000-000000000000}','SourceProcessId':'100'}
                self.assertEqual(evaluate(self.attempt,events,[])['outcome'],'attribution-incomplete')

    def test_pid_reuse_does_not_join(self):
        events=copy.deepcopy(self.events);events[0]['time_utc']='2026-09-22T11:00:00Z'
        self.assertEqual(evaluate(self.attempt,events,[])['outcome'],'invalid')
    def test_fixture_failure_before_launch_is_one_invalid_slot(self):
        self.attempt.update(process={'pid': None, 'start_utc': None, 'end_utc': None}, behavior_ok=False)
        result = evaluate(self.attempt, self.events, [])
        self.assertEqual(result['outcome'], 'invalid')
        self.assertEqual(result['process_guids'], [])

    def test_inherited_shell_requires_the_selected_logon_context(self):
        self.attempt['case_id'] = 'inherited_shell'
        for user, logon, outcome in (
            (r'LAB\Administrator', '0x51ab', 'prerequisite-unmet'),
            ('', '', 'prerequisite-unverified'),
            (r'NT AUTHORITY\SYSTEM', '0x3e7', 'valid-miss'),
        ):
            with self.subTest(user=user, logon=logon):
                self.events[0]['fields'].update(User=user, LogonId=logon)
                result = evaluate(self.attempt, self.events, [])
                self.assertEqual(result['outcome'], outcome)
                self.assertEqual(result['valid'], outcome == 'valid-miss')
        self.attempt['mode'] = 'control'
        self.events[0]['fields'].update(User=r'LAB\Administrator', LogonId='0x51ab')
        self.assertEqual(evaluate(self.attempt, self.events, [])['outcome'], 'control-pass')

    def test_inherited_shell_alert_belongs_to_the_direct_version_query(self):
        self.attempt['case_id'] = 'inherited_shell'
        self.events[0]['fields'].update(User=r'NT AUTHORITY\SYSTEM', LogonId='0x3e7')
        cmd = r'C:\Windows\System32\cmd.exe'
        child = dict(event_id=1, record_id=3, time_utc=self.events[0]['time_utc'], fields=dict(
            ProcessId='101', ProcessGuid='child', ParentProcessGuid='probe', Image=cmd))
        self.events.append(child)
        alert = [dict(RuleID='target', RecordID='3')]
        for command in ('cmd.exe /d /c ver', cmd + ' /d /c ver', '"' + cmd + '" /d /c ver'):
            child['fields']['CommandLine'] = command
            self.assertEqual(evaluate(self.attempt, self.events, alert)['outcome'], 'alert')
        child['fields']['CommandLine'] = 'cmd.exe /c echo hello'
        self.assertEqual(evaluate(self.attempt, self.events, alert)['outcome'], 'valid-miss')
        child['fields'].update(CommandLine='cmd.exe /d /c ver', ParentProcessGuid='other')
        self.assertEqual(evaluate(self.attempt, self.events, alert)['outcome'], 'valid-miss')

    def test_control_alert_is_failure(self):
        self.attempt['mode']='control'
        self.assertEqual(evaluate(self.attempt,self.events,[dict(RuleID='target',RecordID='2')])['outcome'],'control-failed')
    def test_control_alert_on_another_selected_rule_is_retained(self):
        self.attempt['mode']='control'
        result=evaluate(self.attempt,self.events,[dict(RuleID='other',RecordID='2')],True,{'target','other'})
        self.assertTrue(result['valid'])
        self.assertEqual(result['outcome'],'control-failed')
        self.assertEqual(result['matched_selected_rule_ids'],['other'])

    def test_zero_guid_alert_is_not_a_valid_miss(self):
        events=copy.deepcopy(self.events)
        events[1]['fields']=dict(ProcessGuid='{00000000-0000-0000-0000-000000000000}',ProcessId='100',UtcTime='2026-09-22 12:00:00.500')
        events[1]['time_utc']='2026-09-22T12:00:03Z'
        result=evaluate(self.attempt,events,[dict(RuleID='target',RecordID='2')])
        self.assertEqual(result['outcome'],'attribution-incomplete')
        self.assertFalse(result['valid'])
        self.assertEqual(result['unattributed_target_record_ids'],['2'])
    def test_stale_nonzero_guid_during_probe_is_incomplete(self):
        events=copy.deepcopy(self.events)
        events[1]['fields']=dict(ProcessGuid='old-conhost-guid',ProcessId='100',Image=r'C:\Windows\System32\conhost.exe')
        result=evaluate(self.attempt,events,[dict(RuleID='target',RecordID='2')])
        self.assertEqual(result['outcome'],'attribution-incomplete')
        self.assertEqual(result['conflicting_guid_record_ids'],['2'])
        self.assertEqual(result['target_record_ids'],[])
        self.assertEqual(result['unattributed_target_record_ids'],['2'])
    def test_later_pid_reuse_does_not_invalidate_probe(self):
        events=copy.deepcopy(self.events)
        events.append(dict(record_id=3,event_id=3,time_utc='2026-09-22T12:00:20Z',fields=dict(ProcessGuid='later-process',ProcessId='100')))
        events.append(dict(record_id=4,event_id=1,time_utc='2026-09-22T12:00:19Z',fields=dict(ProcessGuid='later-process',ProcessId='100',Image=r'C:\Windows\other.exe')))
        result=evaluate(self.attempt,events,[dict(RuleID='target',RecordID='2')])
        self.assertEqual(result['outcome'],'alert')
    def test_delayed_dns_with_stale_guid_is_not_a_valid_miss(self):
        events=copy.deepcopy(self.events)
        events.append(dict(record_id=3,event_id=22,time_utc='2026-09-22T12:00:03Z',
                           fields=dict(ProcessGuid='old-svchost',ProcessId='100',
                                       Image=r'C:\Windows\System32\svchost.exe',
                                       QueryName='api.ipify.org',UtcTime='2026-09-22 11:59:59.500')))
        result=evaluate(self.attempt,events,[])
        self.assertEqual(result['outcome'],'attribution-incomplete')
        self.assertFalse(result['valid'])
        self.assertEqual(result['conflicting_guid_record_ids'],['3'])
        self.assertEqual(result['target_record_ids'],[])

    def test_unproven_later_pid_reuse_is_ambiguous(self):
        events=copy.deepcopy(self.events)
        events.append(dict(record_id=3,event_id=3,time_utc='2026-09-22T12:00:03Z',
                           fields=dict(ProcessGuid='unknown',ProcessId='100')))
        self.assertEqual(evaluate(self.attempt,events,[])['outcome'],'attribution-incomplete')

    def test_stale_matching_guid_after_pid_reuse_is_ambiguous(self):
        # Reproduced in a shared native capture: a registry control ended, its
        # PID was reused by a TCP probe, then EID3 retained the old GUID.
        for mode in ['active','control']:
            for event_id in [3,22]:
                for alerts in [[],[dict(RuleID='target',RecordID='2')]]:
                    attempt=copy.deepcopy(self.attempt);attempt['mode']=mode
                    events=copy.deepcopy(self.events)
                    events[1].update(event_id=event_id,time_utc='2026-09-22T12:00:45Z')
                    events.append(dict(record_id=3,event_id=1,time_utc='2026-09-22T12:00:42Z',
                                       fields=dict(ProcessGuid='new-probe',ProcessId='100',Image=attempt['executable'])))
                    result=evaluate(attempt,events,alerts)
                    self.assertFalse(result['valid'])
                    self.assertEqual(result['outcome'],'attribution-incomplete')
                    self.assertEqual(result['reused_owner_record_ids'],['2'])

    def test_missing_start_is_invalid(self):
        self.assertEqual(evaluate(self.attempt,self.events[1:],[])['outcome'],'invalid')

    def test_staged_binary_must_match_manifest(self):
        self.attempt.update(sha256='expected',staged_sha256='different')
        self.assertEqual(evaluate(self.attempt,self.events,[dict(RuleID='target',RecordID='2')])['outcome'],'invalid')
        self.attempt['staged_sha256']='expected'
        self.events[0]['fields']['Hashes']='SHA256=previous-case'
        self.assertEqual(evaluate(self.attempt,self.events,[dict(RuleID='target',RecordID='2')])['outcome'],'alert')

    def test_campaign_aborted_before_first_attempt_is_not_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,value in {'events.json':[], 'health.json':{'log_overwritten':False,'sysmon_service':'Running','error_events':[]},
                               'run-plan.json':{'cases':['registry_run_key'],'expected_attempts':2}}.items():
                (root/name).write_text(json.dumps(value))
            (root/'alerts.csv').write_text('RuleID,RecordID\n')
            (root/'detector-exit.txt').write_text('0')
            (root/'execution-error.txt').write_text('Fixture precondition failed')
            result=analyze(root)
            self.assertFalse(result['healthy']);self.assertFalse(result['complete'])
            self.assertEqual(result['recorded_attempts'],0)
            command=subprocess.run([sys.executable,str(Path(__file__).with_name('analyze.py')),str(root)],capture_output=True)
            self.assertEqual(command.returncode,1)

if __name__=='__main__':unittest.main()
