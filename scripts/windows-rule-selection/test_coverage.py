import csv
import json
import unittest

from select_rules import INVENTORY, METADATA, ROOT


class CoverageTests(unittest.TestCase):
    def test_fixed_roster_provenance_and_existing_implementations(self):
        def read(path):
            with path.open(encoding="utf-8", newline="") as stream:
                return list(csv.DictReader(stream))
        rows = read(METADATA.with_name("coverage.csv"))
        selected = read(METADATA.with_name("selected.csv"))
        self.assertEqual([r["rule_id"] for r in rows], [r["rule_id"] for r in selected])
        inventory = {r["rule_id"]: r for r in read(INVENTORY)}
        windows = ROOT / "ttp-composite/windows"
        existing = {r["rule_id"]: r for r in json.loads((windows/"harness/selection.json").read_text())["candidates"]}
        for row in rows:
            with self.subTest(rule=row["rule_id"]):
                key = row["rule_id"]
                self.assertEqual(row["rule_sha256"], inventory[key]["sha256"])
                self.assertEqual(row["rule_path"], inventory[key]["path"])
                self.assertTrue(row["condition"] and row["contract"] and row["author"])
                self.assertIn(row["route"], ("existing", "native", "event-only"))
                self.assertEqual(row["route"] == "existing", key in existing)
                if key in existing:
                    self.assertEqual(row["case_id"], existing[key]["case_id"])
                    for lang in ("c", "cpp", "go", "rust"):
                        self.assertTrue((windows / lang / row["case_id"]).is_dir())
