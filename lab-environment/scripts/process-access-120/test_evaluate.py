import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from evaluate import RULE, main


class LocalQueryAttribution(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.roster = self.folder / "roster.csv"
        self.roster.write_text(f"sampled_rule_id,implementation_rule_id\noriginal,{RULE}\n")
        self.events = {}
        for mode in ("active", "control"):
            target = "fixture/" + mode
            receipt = dict(pid=30, child_pid=31, source="probe", target=target, sha256="01", exit_code=0)
            (self.folder / f"{mode}-process.json").write_text(json.dumps(receipt))
            self.events[mode] = [
                (1, 11, dict(ProcessId="30", ProcessGuid="source", Image="probe", Hashes="SHA256=01")),
                (1, 12, dict(ProcessId="31", ProcessGuid="child", ParentProcessGuid="source",
                             Image=target, Hashes="SHA256=01")),
                (10, 13, dict(SourceProcessGUID="source", TargetProcessGUID="child",
                              SourceImage="probe", TargetImage=target)),
            ]
            self.alerts(mode, [])
        self.alerts("active", [(RULE, 13)])
        mocked = patch("evaluate.read_events", side_effect=lambda path: self.events[path.stem])
        mocked.start()
        self.addCleanup(mocked.stop)

    def alerts(self, mode, rows):
        with (self.folder / f"{mode}-alerts.csv").open("w") as stream:
            stream.write("Channel,EventID,RuleID,RecordID\n")
            for rule, record in rows:
                stream.write(f"Sysmon,10,{rule},{record}\n")

    def qualifies(self):
        main(self.folder, self.roster)
        return json.loads((self.folder / "verdict.json").read_text())["pilot_qualified"]

    def test_requires_same_record_and_rule(self):
        self.assertTrue(self.qualifies())
        self.alerts("active", [(RULE, 14), ("other", 13)])
        self.assertFalse(self.qualifies())

    def test_control_requires_event_even_when_quiet(self):
        self.events["control"].pop()
        with self.assertRaisesRegex(ValueError, "no attributable"):
            self.qualifies()

    def test_unrelated_child_and_different_binary_rejected(self):
        fields = self.events["active"][1][2]
        fields["ParentProcessGuid"] = "other"
        with self.assertRaisesRegex(ValueError, "lineage mismatch"):
            self.qualifies()
        fields.update(ParentProcessGuid="source", Hashes="SHA256=02")
        with self.assertRaisesRegex(ValueError, "process creation"):
            self.qualifies()

    def test_other_sampled_alert_on_control_is_disqualifying(self):
        self.alerts("control", [("original", 13)])
        self.assertFalse(self.qualifies())
