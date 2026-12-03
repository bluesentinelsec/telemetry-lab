import copy
import csv
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from xml.etree import ElementTree as ET

import blocked_executable_case as case


class BlockedExecutableTest(unittest.TestCase):
    def test_policy_scope_and_cohort(self):
        root = Path(__file__).resolve().parents[3]
        policy = (root / "lab-environment/config/sysmon.xml").read_bytes().replace(b"\r\n", b"\n")
        tree = ET.fromstring(case.sensor_profile(policy))
        group = tree.find(".//RuleGroup[@name='SupplementalExecutable']")
        self.assertEqual(group.get("groupRelation"), "or")
        matches = group.findall("FileBlockExecutable/TargetFilename")
        self.assertEqual(len(matches), 8)
        self.assertEqual({m.text for m in matches}, {
            str(case.ATTEMPTS / r / "active" / case.NAMES["active"]) for r in case.RUNTIMES})
        self.assertTrue(all(m.get("condition") == "is" for m in matches))
        profile_script = Path(__file__).with_name("qualification-profile.ps1").read_text()
        self.assertIn("name='blocking-executable'; sha256='" + case.digest(case.sensor_profile(policy)) + "'", profile_script)
        with self.assertRaises(ValueError):
            case.sensor_profile(policy + b"x")
        with (root / "docs/windows-rule-selection/amendment-01/selected.csv").open() as f:
            sampled = list(csv.DictReader(f))
        self.assertEqual(len(sampled), 56)
        self.assertNotIn(case.RULE, {r["rule_id"] for r in sampled})

    def test_working_roster_replaces_only_the_shredding_case(self):
        docs = Path(__file__).resolve().parents[3] / "docs/windows-rule-selection"
        with (docs / "amendment-01/selected.csv").open() as f:
            sampled = {r["rule_id"]: r for r in csv.DictReader(f)}
        with (docs / "amendment-02/implementation-roster.csv").open() as f:
            roster = list(csv.DictReader(f))
        self.assertCountEqual((r["sampled_rule_id"] for r in roster), list(sampled))
        self.assertEqual(len({r["implementation_rule_id"] for r in roster}), 56)
        for row in roster:
            original = sampled[row["sampled_rule_id"]]
            self.assertEqual(row["family"], original["family"])
            if original["rule_id"] == "68f30671-6137-9dd2-97aa-cc8958cbd7cc":
                self.assertEqual(row["implementation_rule_id"], case.RULE)
                self.assertEqual(row["implementation_title"], "Sysmon Blocked Executable")
            else:
                self.assertEqual(row["implementation_rule_id"], original["rule_id"])
                self.assertEqual(row["implementation_title"], original["title"])

    def test_detector_amendment_preserves_every_other_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rule = root / case.RULE_PATH
            rule.parent.mkdir(parents=True)
            rule.write_bytes(b"publisher yaml")
            exclusions = root / "rules/config/exclude_rules.txt"
            exclusions.parent.mkdir()
            remaining = b"# keep original comment and line endings\r\nother # reason\r\n"
            original = remaining + case.RULE.encode() + b" # superseded\r\n"
            exclusions.write_bytes(original)
            with patch.object(case, "EXCLUDE_SHA", case.digest(original)), patch.object(
                    case, "RULE_SHA", case.digest(rule.read_bytes())):
                receipt = case.enable_rule(root)
                self.assertEqual(exclusions.read_bytes(), remaining)
                self.assertEqual(receipt["supplemental_exclusions_sha256"], case.digest(remaining))
                with self.assertRaises(ValueError):
                    case.enable_rule(root)
                exclusions.write_bytes(original)
                rule.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    case.enable_rule(root)
                self.assertEqual(exclusions.read_bytes(), original)

    def setUp(self):
        self.attempts, self.events, self.alarms = [], [], set()
        for runtime in case.RUNTIMES:
            for mode in case.NAMES:
                pid = len(self.attempts) + 100
                image, target = runtime + ".exe", mode + ".exe"
                active = mode == "active"
                self.attempts.append(dict(runtime=runtime, mode=mode, pid=pid, image=image,
                                          sha256="ab", source_sha256="cd", copy_exit=0, target=target,
                                          target_sha256=None if active else "cd"))
                fields = dict(ProcessId=str(pid), ProcessGuid=str(pid), Image=image)
                self.events.append(dict(fields, eid=1, record=pid*2, Hashes="SHA256=AB",
                                        CommandLine=f"{image} {mode}"))
                if active:
                    self.events.append(dict(fields, eid=27, record=pid*2+1, TargetFilename=target,
                                            Hashes="SHA256=CD"))
                    self.alarms.add(pid*2+1)

    def results(self):
        return case.evaluate(self.attempts, self.events, set(), self.alarms)

    def test_qualification_requires_matching_native_evidence(self):
        self.assertTrue(all(r["passed"] for r in self.results()))
        for field, value in [("ProcessGuid", "wrong"), ("Image", "wrong"), ("ProcessId", "wrong"),
                             ("TargetFilename", "wrong"), ("Hashes", "SHA256=00"), ("record", 0)]:
            with self.subTest(field=field):
                events = copy.deepcopy(self.events)
                events[2][field] = value
                self.assertFalse(case.evaluate(self.attempts, events, set(), self.alarms)[1]["passed"])
        self.alarms.discard(self.events[2]["record"])
        self.assertFalse(self.results()[1]["passed"])

    def test_same_binary_control_and_block_postconditions(self):
        self.attempts[0]["target_sha256"] = None
        self.attempts[1]["target_sha256"] = "cd"
        self.assertFalse(self.results()[0]["passed"])
        self.assertFalse(self.results()[1]["passed"])
        with self.assertRaises(ValueError):
            case.evaluate(self.attempts[:-1], self.events, set(), self.alarms)
        self.assertFalse(any(r["passed"] for r in case.evaluate(self.attempts, self.events, {1}, self.alarms)))
