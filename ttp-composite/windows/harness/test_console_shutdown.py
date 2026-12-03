import copy
import unittest
from analyze import evaluate

class ConsoleShutdownTest(unittest.TestCase):
    def setUp(self):
        self.fixture = r'C:\lab\fixtures\keepass-mock\KeePass.exe'
        self.clock = '2026-12-03T12:00:00Z'
        self.attempt = dict(case_id='keepass_console', mode='active', rule_id='rule', runtime='ucrt',
                            executable=r'C:\tests\measured.exe', fixture_actor=self.fixture, fixture_pid=42,
                            fixture_sha256='ba'*32, behavior_ok=True,
                            process=dict(pid=41, start_utc=self.clock, end_utc='2026-12-03T12:00:01Z'))
        def event(record, eid, **fields):
            return dict(record_id=record, event_id=eid, time_utc=self.clock, fields=fields)
        self.events = [
            event(1, 1, Image=self.attempt['executable'], ProcessId='41', ProcessGuid='parent'),
            event(2, 1, Image=self.fixture, ProcessId='42', ProcessGuid='child', ParentProcessGuid='parent',
                  Hashes='SHA256='+'BA'*32),
            event(3, 8, TargetImage=self.fixture, TargetProcessId='42', TargetProcessGuid='child',
                  SourceProcessGuid='broker', SourceProcessId='55', SourceImage=r'C:\Windows\System32\csrss.exe',
                  UtcTime=self.clock, StartFunction='CtrlRoutine'),
        ]
        self.alerts = [dict(RuleID='rule', RecordID='3')]

    def test_only_owned_child_and_expected_broker_event_receive_active_credit(self):
        result = evaluate(self.attempt, self.events, self.alerts)
        self.assertEqual(('alert', ['3']), (result['outcome'], result['target_record_ids']))
        for index, changes in [(1, dict(Hashes='')), (1, dict(ParentProcessGuid='someone-else')),
                               (2, dict(TargetProcessGuid='other')), (2, dict(TargetProcessId='9')),
                               (2, dict(SourceImage='other.exe')), (2, dict(StartFunction='other')),
                               (2, dict(UtcTime='2026-12-03T12:01:00Z'))]:
            with self.subTest(changes=changes):
                events = copy.deepcopy(self.events)
                events[index]['fields'].update(changes)
                self.assertEqual(evaluate(self.attempt, events, self.alerts)['outcome'], 'attribution-incomplete')

    def test_control_requires_its_child_and_detects_other_sources(self):
        self.attempt['mode'] = 'control'
        self.assertEqual(evaluate(self.attempt, self.events[:2], [])['outcome'], 'control-pass')
        self.assertEqual(evaluate(self.attempt, self.events[:1], [])['outcome'], 'attribution-incomplete')
        self.events[2]['fields']['SourceImage'] = 'unrelated.exe'
        self.assertEqual(evaluate(self.attempt, self.events, self.alerts)['outcome'], 'control-failed')
