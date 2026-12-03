import csv
import unittest
from collections import Counter

import amendment_03 as amend


def read(relative):
    with (amend.DOCS / relative).open() as f:
        return list(csv.DictReader(f))


class ProcessAccessAmendmentTest(unittest.TestCase):
    def test_complete_frame_and_single_replacement(self):
        before = read("amendment-02/implementation-roster.csv")
        after = read("amendment-03/implementation-roster.csv")
        frame = read("amendment-03/frame.csv")
        self.assertEqual(len(before), len(after))
        self.assertEqual(len({r["implementation_rule_id"] for r in after}), 56)
        self.assertEqual([r["sampled_rule_id"] for r in before], [r["sampled_rule_id"] for r in after])
        changes = [(a,b) for a,b in zip(before, after) if a != b]
        (old, new), = changes
        self.assertEqual(old["implementation_rule_id"], amend.SEAT)
        self.assertEqual(old["family"], new["family"])
        inventory = amend.original.read_pinned_csv(amend.original.INVENTORY, amend.original.INVENTORY_SHA256)
        metadata = amend.original.read_pinned_csv(amend.original.METADATA, amend.original.METADATA_SHA256)
        members = amend.original.make_frame(inventory, metadata)[amend.FAMILY]
        self.assertCountEqual([r["rule_id"] for r in frame], [r["rule_id"] for r in members])
        self.assertEqual(Counter(r["in_roster"] for r in frame), {"True": 2, "False": 29})
        expected = [r for r in frame if r["in_roster"] == "False" and r["shares_tag"] == "True"]
        self.assertEqual(expected, [r for r in frame if r["eligible"] == "True"])
        winner, = expected
        self.assertEqual(winner["rule_id"], new["implementation_rule_id"])
        self.assertEqual(winner["title"], new["implementation_title"])
