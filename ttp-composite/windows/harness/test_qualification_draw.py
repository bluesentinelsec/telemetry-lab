import csv
import hashlib
import re
import unittest
from pathlib import Path


class QualificationDrawTest(unittest.TestCase):
    def test_full_run_digest_matches_every_id_in_the_approved_draw(self):
        root = Path(__file__).resolve().parents[3]
        with (root / 'docs/windows-rule-selection/amendment-01/selected.csv').open() as stream:
            ids = sorted(row['rule_id'].lower() for row in csv.DictReader(stream))
        self.assertEqual(len(set(ids)), 56)
        digest = hashlib.sha256(('\n'.join(ids) + '\n').encode('ascii')).hexdigest()
        source = Path(__file__).with_name('qualify_lab.ps1').read_text()
        self.assertEqual(re.findall(r"\$digest -ne '([0-9a-f]{64})'", source), [digest])
