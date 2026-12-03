import csv
import json
import unittest
from pathlib import Path
from run_native import CALENDAR, CHILDREN, FILES, SYSTEM

ROOT = Path(__file__).resolve().parents[3]


def read_csv(name):
    with (ROOT / "docs/windows-rule-selection" / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class ScopeTest(unittest.TestCase):
    def test_frozen_draw_and_implementations(self):
        selected = read_csv("amendment-01/selected.csv")
        ledger = read_csv("native-scope.csv")
        self.assertEqual(len(selected), 56)
        self.assertCountEqual([r["rule_id"] for r in selected], [r["rule_id"] for r in ledger])
        self.assertEqual(len({r["rule_id"] for r in ledger}), 56)
        self.assertTrue(all(r["contract"] for r in ledger))
        spec = json.loads((ROOT / "ttp-composite/windows/harness/selection.json").read_text())
        implemented = {r["case_id"]: r["rule_id"] for r in ledger if r["disposition"] == "native"}
        self.assertEqual(implemented, {c["case_id"]: c["rule_id"] for c in spec["candidates"]})
        self.assertEqual(set(implemented), FILES.keys() | SYSTEM | CHILDREN | CALENDAR)
        for language, ext in [("c", "c"), ("cpp", "cpp"), ("go", "go"), ("rust", "rs")]:
            files = (ROOT / "ttp-composite/windows" / language).glob("*/main." + ext)
            self.assertNotIn("blocked_executable", implemented)
            self.assertCountEqual((p.parent.name for p in files), set(implemented) | {"blocked_executable", "local_image_query"})
