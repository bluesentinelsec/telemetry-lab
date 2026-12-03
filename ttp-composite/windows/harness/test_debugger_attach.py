import copy
import unittest
from analyze import evaluate


class OwnWorkerDebuggerTest(unittest.TestCase):
    clock = '2026-12-03T12:00:00Z'

    def setUp(self):
        worker = r'C:\lab\fixtures\print-worker-mock\spoolsv.exe'
        parent = r'C:\probe\debugger_attach.exe'
        self.attempt = dict(case_id='debugger_attach', mode='active', rule_id='rule', runtime='ucrt',
                            executable=parent, executable_sha256='ab'*32, fixture_actor=worker,
                            fixture_pid=42, fixture_sha256='cd'*32, behavior_ok=True,
                            process=dict(pid=41, start_utc=self.clock, end_utc='2026-12-03T12:00:01Z'))

        def event(record, eid, **fields):
            return dict(record_id=record, event_id=eid, time_utc=self.clock, fields=fields)

        self.events = [
            event(1, 1, Image=parent, ProcessId='41', ProcessGuid='parent', Hashes='SHA256='+'AB'*32),
            event(2, 1, Image=worker, ProcessId='42', ProcessGuid='child', ParentProcessGuid='parent',
                  Hashes='SHA256='+'CD'*32),
            event(3, 8, TargetImage=worker, TargetProcessId='42', TargetProcessGuid='child',
                  SourceProcessGuid='parent', SourceProcessId='41', SourceImage=parent, UtcTime=self.clock),
        ]
        self.alerts = [dict(RuleID='rule', RecordID='3')]

    def test_active_requires_both_process_identities_and_same_record(self):
        self.assertEqual(evaluate(self.attempt, self.events, self.alerts)['outcome'], 'alert')
        for index, changes in [(0, dict(Hashes='')), (1, dict(ParentProcessGuid='someone-else')),
                               (1, dict(Hashes='')), (2, dict(TargetProcessGuid='another')),
                               (2, dict(SourceProcessGuid='broker')), (2, dict(TargetProcessId='43')),
                               (2, dict(SourceImage='another')), (2, dict(SourceProcessId='29'))]:
            with self.subTest(changes=changes):
                events = copy.deepcopy(self.events)
                events[index]['fields'].update(changes)
                self.assertNotEqual(evaluate(self.attempt, events, self.alerts)['outcome'], 'alert')
        other_record = [dict(RuleID='rule', RecordID='1')]
        self.assertEqual(evaluate(self.attempt, self.events, other_record)['outcome'], 'valid-miss')

    def test_control_requires_owned_child_and_rejects_alerts(self):
        self.attempt['mode'] = 'control'
        self.assertEqual(evaluate(self.attempt, self.events[:2], [])['outcome'], 'control-pass')
        self.assertEqual(evaluate(self.attempt, self.events[:1], [])['outcome'], 'attribution-incomplete')
        self.assertEqual(evaluate(self.attempt, self.events, self.alerts)['outcome'], 'control-failed')

    def test_control_keeps_the_other_sampled_rule_gate(self):
        self.attempt['mode'] = 'control'
        access = dict(record_id=4, event_id=10, time_utc=self.clock,
                      fields=dict(SourceProcessId='41', SourceProcessGuid='parent',
                                  TargetProcessId='42', TargetProcessGuid='child'))
        other_alarm = [dict(RuleID='access-rule', RecordID='4')]
        result = evaluate(self.attempt, self.events[:2] + [access], other_alarm,
                          selected_rule_ids={'rule', 'access-rule'})
        self.assertEqual(result['outcome'], 'control-failed')
        self.assertEqual(result['matched_selected_rule_ids'], ['access-rule'])
