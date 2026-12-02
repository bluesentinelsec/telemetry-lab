from copy import deepcopy
import unittest
from analyze import evaluate


class DriverAttributionTest(unittest.TestCase):
    def setUp(self):
        self.sha = 'af' * 32
        self.path = r'C:\Program Files\TelemetryLabDriver93\attempt123\Temp\fixture.sys'
        self.clock = '2026-12-02T12:00:01Z'
        self.attempt = dict(case_id='driver_temp', mode='active', runtime='ucrt',
                            rule_id='target', executable=r'C:\lab\probe.exe', behavior_ok=True,
                            driver_path=self.path, driver_sha256=self.sha,
                            process=dict(pid=123, start_utc='2026-12-02T12:00:00Z',
                                         end_utc='2026-12-02T12:00:02Z'))
        self.start = dict(record_id=12, event_id=1, time_utc=self.clock,
                          fields=dict(ProcessId='123', ProcessGuid='measured', Image=self.attempt['executable']))
        self.driver = dict(record_id=13, event_id=6, time_utc='2026-12-02T12:00:05Z',
                           fields=dict(UtcTime=self.clock, ImageLoaded=self.path, Hashes='SHA256='+self.sha))

    def evaluate(self, drivers, alerts=()):
        return evaluate(self.attempt, [self.start, *drivers], alerts)

    def test_exact_event_and_rule_join_and_control(self):
        alert = dict(RecordID='13', RuleID='target')
        self.assertEqual('alert', self.evaluate([self.driver], [alert])['outcome'])
        self.assertEqual('valid-miss', self.evaluate([self.driver], [dict(alert, RecordID='12')])['outcome'])
        self.attempt['mode'] = 'control'
        self.assertEqual('attribution-incomplete', self.evaluate([self.driver])['outcome'])
        control = self.path.replace('Temp', 'Control')
        self.attempt['driver_path'] = self.driver['fields']['ImageLoaded'] = control
        self.assertEqual('control-pass', self.evaluate([self.driver])['outcome'])
        self.assertEqual('control-failed', self.evaluate([self.driver], [alert])['outcome'])

    def test_filename_case_qualifies_a_neutral_directory_and_exact_basename(self):
        self.attempt['case_id'] = 'driver_name'
        self.attempt['driver_path'] = self.driver['fields']['ImageLoaded'] = self.path.replace(
            r'Temp\fixture.sys', r'Control\SystemInformer.sys')
        self.assertEqual('alert', self.evaluate([self.driver], [dict(RecordID='13', RuleID='target')])['outcome'])
        self.attempt['driver_path'] = self.driver['fields']['ImageLoaded'] = self.path.replace(
            'fixture.sys', 'NotSystemInformer.sys')
        self.assertEqual('attribution-incomplete', self.evaluate([self.driver])['outcome'])

    def test_missing_duplicate_foreign_or_mistimed_load_is_inconclusive(self):
        self.assertEqual('attribution-incomplete', self.evaluate([])['outcome'])
        self.assertEqual('attribution-incomplete', self.evaluate([self.driver, self.driver])['outcome'])
        for field, value in [('ImageLoaded', self.path.replace('123', '124')),
                             ('Hashes', 'SHA256=' + '55' * 32), ('UtcTime', '2026-12-02T11:58:00Z')]:
            with self.subTest(field=field):
                event = deepcopy(self.driver)
                event['fields'][field] = value
                self.assertEqual('attribution-incomplete', self.evaluate([event])['outcome'])
