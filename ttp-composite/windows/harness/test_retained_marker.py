import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import retained_marker_case
from copy import deepcopy

from analyze import marker_release_records


class MarkerEvidence(unittest.TestCase):
    def test_only_the_child_deleting_its_known_redundant_link_qualifies(self):
        attempt = dict(fixture_actor='alias', marker_path='alias', fixture_sha256='abc')
        child = dict(event_id=1, fields=dict(ParentProcessGuid='parent', Image='Alias', ProcessGuid='child'))
        release = dict(event_id=23, record_id=7, fields=dict(ProcessGuid='child', Image='ALIAS',
                       TargetFilename='alias', Hashes='SHA256=ABC'))
        self.assertEqual({'7'}, marker_release_records(attempt, [child, release], 'parent'))
        for key, value in [('ProcessGuid', 'harness'), ('Image', 'other'), ('TargetFilename', 'other'),
                           ('Hashes', 'SHA256=ABCD')]:
            foreign = deepcopy(release)
            foreign['fields'][key] = value
            with self.subTest(key=key):
                self.assertEqual(set(), marker_release_records(attempt, [child, foreign], 'parent'))
        self.assertEqual(set(), marker_release_records(attempt, [child, release], 'another-parent'))


class RetainedFixtureCleanup(unittest.TestCase):
    def test_failed_actor_preserves_both_links_and_allows_the_next_trial(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(retained_marker_case, "ROOT", Path(temp)):
            root = Path(temp)
            data = b"test template"
            (root / "RetainedMarker.template.exe").write_bytes(data)
            (root / "retained.sha256").write_text(hashlib.sha256(data).hexdigest())
            def fail(*args):
                raise ValueError("fixture actor failed")
            first = {}
            with self.assertRaisesRegex(ValueError, "fixture actor failed"):
                retained_marker_case.check_marker("control", None, root, first, fail)
            saved = Path(first["retained_path"])
            self.assertTrue(saved.samefile(saved.with_suffix(".alias")))
            self.assertFalse((root / "DailyMarker.exe").exists())
            self.assertFalse((root / "RetainedMarker.exe").exists())
            second = {}
            retained_marker_case.check_marker("active", None, root, second,
                                             lambda *args: (root / "DailyMarker.exe").unlink())
            self.assertFalse(saved.samefile(second["retained_path"]))

    def test_fixture_archiving_refuses_an_unrelated_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            expected = root / "expected"
            other = root / "other"
            expected.touch()
            other.touch()
            with self.assertRaisesRegex(ValueError, "Unexpected retained fixture identity"):
                retained_marker_case.archive_fixture_link(other, root / "quarantine", expected.stat())
            self.assertTrue(other.is_file())
