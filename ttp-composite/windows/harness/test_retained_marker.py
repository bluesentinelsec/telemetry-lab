import unittest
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
