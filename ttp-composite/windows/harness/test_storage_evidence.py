from copy import deepcopy
import unittest

from analyze import evaluate


class ScratchEvidenceTest(unittest.TestCase):
    def test_active_requires_the_measured_actor_and_attached_device(self):
        now = "2026-12-02T18:00:00Z"
        attempt = dict(case_id="scratch_read", runtime="ucrt", mode="active", rule_id="raw",
                       executable=r"C:\Temp\reader.exe", scratch_device=r"\Device\Harddisk2\DR2",
                       behavior_ok=True, process=dict(start_utc=now, end_utc=now, pid=20))
        start = dict(record_id=1, event_id=1, time_utc=now,
                     fields=dict(Image=attempt["executable"], ProcessGuid="probe", ProcessId="20"))
        read = dict(record_id=2, event_id=9, time_utc=now,
                    fields=dict(ProcessGuid="probe", Device=attempt["scratch_device"]))
        alerts = [dict(RecordID="2", RuleID="raw")]
        self.assertEqual(evaluate(attempt, [start, read], alerts)["outcome"], "alert")
        for key, value in [("Device", r"\Device\Harddisk0\DR0"), ("ProcessGuid", "helper")]:
            foreign = deepcopy(read)
            foreign["fields"][key] = value
            decision = evaluate(attempt, [start, foreign], alerts)
            self.assertEqual(decision["outcome"], "prerequisite-unverified")
            self.assertEqual(decision["target_record_ids"], [])
