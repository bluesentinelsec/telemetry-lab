import csv
import hashlib
import json
import os
import subprocess
import tempfile
import re
import unittest
from pathlib import Path


class QualificationDrawTest(unittest.TestCase):
    def test_full_run_digest_matches_every_id_in_the_approved_draw(self):
        root = Path(__file__).resolve().parents[3]
        with (root / 'docs/windows-rule-selection/amendment-04/implementation-roster.csv').open() as stream:
            ids = sorted(row['implementation_rule_id'].lower() for row in csv.DictReader(stream))
        self.assertEqual(len(set(ids)), 56)
        digest = hashlib.sha256(('\n'.join(ids) + '\n').encode('ascii')).hexdigest()
        source = Path(__file__).with_name('qualify_lab.ps1').read_text()
        self.assertEqual(re.findall(r"\$digest -ne '([0-9a-f]{64})'", source), [digest])

    @unittest.skipUnless(os.name == 'nt', 'requires Windows PowerShell')
    def test_unfiltered_entry_point_rejects_partial_and_substituted_draws(self):
        root = Path(__file__).resolve().parents[3]
        script = Path(__file__).with_name('qualify_lab.ps1')
        with (root / 'docs/windows-rule-selection/amendment-04/implementation-roster.csv').open() as stream:
            ids = [row['implementation_rule_id'] for row in csv.DictReader(stream)]
        for sample in (ids[:-1], ids[:-1] + [ids[0]], ids[:-1] + ['00000000-0000-0000-0000-000000000000']):
            with self.subTest(size=len(sample)), tempfile.TemporaryDirectory() as tmp:
                payload = Path(tmp)
                (payload / 'harness').mkdir()
                cases = [{'rule_id': rid, 'case_id': str(i)} for i, rid in enumerate(sample)]
                (payload / 'harness' / 'selection.json').write_text(json.dumps({'candidates': cases}))
                output = payload / 'run'
                result = subprocess.run(
                    ['powershell.exe', '-NoProfile', '-NonInteractive', '-File', str(script),
                     '-Payload', str(payload), '-Output', str(output)],
                    capture_output=True, text=True, timeout=30)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Full run requires the 56 amended rule IDs', result.stderr)
                self.assertFalse(output.exists())
