from copy import deepcopy
from datetime import datetime
import unittest
from analyze import log_registration_records


class LogRegistrationTest(unittest.TestCase):
    def test_only_exact_created_log_subscription_in_attempt_window(self):
        now = '2026-12-02T14:00:00+00:00'
        start = datetime.fromisoformat(now)
        attempt = dict(consumer_name='TelemetryLog123', log_destination=r'C:\lab\marker.txt',
                       registration_checked_utc=now)
        event = dict(record_id=14, event_id=20, fields=dict(Operation='Created', Type='Log File',
                     Name=' "TelemetryLog123"', Destination=r' "C:\\lab\\marker.txt"', UtcTime=now))
        self.assertEqual({'14'}, log_registration_records(attempt, [event], start))
        for field, value in [('Name', 'other'), ('Operation', 'Deleted'), ('Type', 'Unknown'),
                             ('Destination', r'C:\different.txt'), ('UtcTime', '2026-12-01T12:00:00Z')]:
            foreign = deepcopy(event)
            foreign['fields'][field] = value
            with self.subTest(field=field):
                self.assertEqual(set(), log_registration_records(attempt, [foreign], start))
