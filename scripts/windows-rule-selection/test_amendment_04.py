import hashlib
import json
import unittest
from collections import Counter

import amendment_04 as amend


class ProcessAccessDrawTest(unittest.TestCase):
    def test_full_frame_ranking_and_roster(self):
        directory = amend.DIRECTORY
        record = json.loads((directory / "draw.json").read_text())
        before, frame = amend.inputs()
        ranked, roster = amend.reproduce()
        self.assertEqual(record["family"], amend.FAMILY)
        self.assertEqual(record["replaced_implementation_id"], amend.OUTGOING)
        self.assertEqual(Counter(r["decision"] for r in frame),
                         {"reserved-sampled-id": 2, "outgoing-case": 1, "eligible": 28})
        assigned = {r[k] for r in before for k in ("sampled_rule_id", "implementation_rule_id")}
        eligible = {r["rule_id"] for r in frame if r["rule_id"] not in assigned}
        expected = sorted((hashlib.sha256(f"{record['seed']}|{uid}".encode()).hexdigest(), uid)
                          for uid in eligible)
        self.assertEqual([(r["digest"], r["rule_id"]) for r in ranked], expected)
        self.assertEqual([r["rank"] for r in ranked], list(range(1, 29)))
        self.assertEqual(len({r["implementation_rule_id"] for r in roster}), 56)
        self.assertEqual(len(before), len(roster))
        changed, = [(a, b) for a, b in zip(before, roster) if a != b]
        old, new = changed
        self.assertEqual(old["implementation_rule_id"], amend.OUTGOING)
        self.assertEqual(new, dict(old, implementation_rule_id=expected[0][1],
                                   implementation_title=ranked[0]["title"]))
        for name, rows, fields in (("frame.csv", frame, amend.FRAME_FIELDS),
                                   ("ranking.csv", ranked, amend.RANK_FIELDS),
                                   ("implementation-roster.csv", roster, roster[0].keys())):
            self.assertEqual(amend.csv_bytes(rows, fields), (directory / name).read_bytes())
