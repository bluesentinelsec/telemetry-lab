import csv
import hashlib
import io
import random
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import select_rules as study


# Proposed allocation applied to the pinned frame, expressed independently
# of the implementation's integer apportionment.
EXPECTED = {
    "Alternate stream": (9, 2), "Blocking": (1, 1), "DNS": (28, 2),
    "Driver load": (10, 2), "Executable detection": (2, 2), "File creation": (222, 5),
    "File deletion": (14, 2), "Image load": (124, 3), "Named pipe": (19, 2),
    "Network connection": (62, 3), "Process access": (31, 2), "Process creation": (1414, 18),
    "Raw access": (1, 1), "Registry": (277, 5), "Remote thread": (15, 2),
    "Timestamp change": (2, 2), "WMI": (2, 2),
}
SEED = "b63c4fff8dcf47a372a1c39c385a037c367c2fc3dae6575ad3ef4af9b1f2e445"


def cli(*args):
    return subprocess.check_output([sys.executable, study.__file__, *args])


class DrawTests(unittest.TestCase):
    def test_filter_and_join(self):
        def rule(name, origin="sigma", eligible="True"):
            return dict(rule_id=name, origin=origin, static_scope_eligible=eligible)
        inventory = [rule("sysmon"), rule("security"), rule("mixed"), rule("native", "hayabusa"),
                     rule("disabled", eligible="False")]
        metadata = [dict(rule_id=name, event_ids="1", channels=channel) for name, channel in
                    [("sysmon", study.SYSMON), ("security", "Security"), ("mixed", "Security|" + study.SYSMON)]]
        self.assertEqual(study.make_frame(inventory, metadata), {"Process creation": [inventory[0]]})
        for broken in (metadata[:-1], metadata + metadata[:1], metadata + [dict(rule_id="extra")]):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                study.make_frame(inventory, broken)

    def test_referenced_events_include_filters_and_nested_alternatives(self):
        fields = {"EventID": set(), "Channel": set()}
        study.references({"selection": [{"EventID": [12, 13]}, {"Channel": study.SYSMON}],
                          "filter": {"EventID|all": 14}, "condition": "selection and not filter"}, fields)
        self.assertEqual(fields, {"EventID": {"12", "13", "14"}, "Channel": {study.SYSMON}})
        self.assertEqual(study.event_family("12|13|14"), "Registry")
        for values in ("1|12", "", "12|unknown", "999"):
            self.assertEqual(study.event_family(values), study.OTHER)

    def test_floors_capacity_and_alphabetical_remainder_tie(self):
        sizes = {"Zulu": 5, "Alpha": 5, "Only": 1}
        self.assertEqual(study.quotas(sizes, 6), {"Zulu": 2, "Alpha": 3, "Only": 1})
        self.assertEqual(study.quotas(sizes, 11), sizes)
        self.assertEqual(study.quotas({"Only": 1}, 1), {"Only": 1})
        for impossible in (4, 12):
            with self.assertRaises(ValueError):
                study.quotas(sizes, impossible)

    def test_digest_tie_uses_lowercase_id(self):
        rules = [dict(rule_id=k, title="sample") for k in ("C", "B", "A")]
        with patch.object(study, "sha256", return_value="collision"):
            rows = list(study.rank_rules({"Registry": rules}, 2))
        self.assertEqual([r["rule_id"] for r in rows if r["selected"]], ["a", "b"])

    def test_pinned_cli_draw_matches_independent_order_and_committed_roster(self):
        output = cli()
        self.assertEqual(output, (study.METADATA.parent / "selected.csv").read_bytes())
        all_rows = list(csv.DictReader(io.StringIO(cli("--all").decode("utf-8"))))
        selected = list(csv.DictReader(io.StringIO(output.decode("utf-8"))))
        self.assertEqual([r for r in all_rows if r["selected"] == "True"], selected)
        self.assertEqual(len(selected), 56)
        self.assertEqual(len(all_rows), 2233)
        self.assertEqual(len({r["rule_id"] for r in all_rows}), 2233)
        self.assertEqual(Counter(r["family"] for r in all_rows), {k: n for k, (n, _) in EXPECTED.items()})
        for family, (size, quota) in EXPECTED.items():
            rows = [r for r in all_rows if r["family"] == family]
            # Independent oracle for the exact preimage, digest order, cutoff and ties.
            keys = sorted((hashlib.sha256((SEED + "|" + r["rule_id"].lower()).encode()).hexdigest(),
                           r["rule_id"]) for r in rows)
            self.assertEqual([(r["digest"], r["rule_id"]) for r in rows], keys)
            self.assertEqual([int(r["rank"]) for r in rows], list(range(1, size + 1)))
            self.assertTrue(all((int(r["family_size"]), int(r["quota"])) == (size, quota) for r in rows))
            self.assertEqual([r["rule_id"] for r in selected if r["family"] == family],
                             [rule_id for _, rule_id in keys[:quota]])

    def test_row_order_and_historical_outcomes_do_not_affect_draw(self):
        inventory = study.read_pinned_csv(study.INVENTORY, study.INVENTORY_SHA256)
        metadata = study.read_pinned_csv(study.METADATA, study.METADATA_SHA256)
        def draw():
            return list(study.rank_rules(study.make_frame(inventory, metadata), study.BUDGET))
        expected = draw()
        rng = random.Random(12)
        rng.shuffle(inventory)
        rng.shuffle(metadata)
        for row in inventory:
            row.update(selected=rng.choice(["True", "False"]), validation_status="no alert")
        self.assertEqual(draw(), expected)

    def test_changed_snapshot_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "changed.csv"
            path.write_bytes(b"rule_id\nother\n")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                study.read_pinned_csv(path, study.METADATA_SHA256)
