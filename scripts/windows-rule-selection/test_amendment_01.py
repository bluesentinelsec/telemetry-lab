import csv
import hashlib
import json
import unittest
from collections import Counter
import amendment_01 as amend


class AmendmentTest(unittest.TestCase):
    def test_amended_roster_and_complete_ranking(self):
        root = amend.DIRECTORY
        with (root.parent / 'selected.csv').open() as stream:
            old = list(csv.DictReader(stream))
        with (root / 'frame.csv').open() as stream:
            frame = list(csv.DictReader(stream))
        record = json.loads((root / 'draw.json').read_text())
        self.assertEqual(record['original_rule_id'], '9e46a1da-a1a9-6f30-dd2d-32a32069a03b')
        self.assertNotEqual(record['seed'], amend.original.SEED)
        self.assertEqual(len(bytes.fromhex(record['seed'])), 32)
        self.assertEqual(Counter(r['decision'] for r in frame),
                         {'eligible': 41, 'original-selection': 3, 'external-destination': 18})
        ranked, active = amend.reproduce()
        self.assertEqual(len(active), 56)
        ids = {r['rule_id'] for r in active}
        self.assertEqual(len(ids), 56)
        self.assertEqual({r['rule_id'] for r in old} - ids, {record['original_rule_id']})
        winner = '97ba1a2d-776f-ce9c-7573-ca9ae9d0dcb5'
        self.assertEqual(ids - {r['rule_id'] for r in old}, {winner})
        self.assertEqual(Counter(r['family'] for r in active), Counter(r['family'] for r in old))
        expected = sorted((hashlib.sha256(f"{record['seed']}|{r['rule_id']}".encode()).hexdigest(), r['rule_id'])
                          for r in frame if r['decision'] == 'eligible')
        self.assertEqual([(r['digest'], r['rule_id']) for r in ranked], expected)
        self.assertEqual(ranked[0]['rule_id'], winner)
        self.assertEqual(amend.csv_bytes(ranked, amend.RANK_FIELDS), (root / 'ranking.csv').read_bytes())
        self.assertEqual(amend.csv_bytes(active, amend.ROSTER_FIELDS), (root / 'selected.csv').read_bytes())
