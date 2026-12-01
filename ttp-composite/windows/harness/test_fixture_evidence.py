import unittest
from analyze import COMPONENT_IMPHASHES, fixture_evidence


class FixtureEvidenceTest(unittest.TestCase):
    def test_registry_match_uses_the_measured_descendant_and_the_owned_key(self):
        path = r'HKCR\ms-msdt\TelemetryLab-ab'
        attempt = dict(case_id='classes_marker', requested_registry_path=path, value_name='TelemetryMarker')
        def setting(actor, root):
            return dict(event_id=13, fields=dict(ProcessGuid=actor, TargetObject=root + path[4:] + r'\TelemetryMarker'))
        rows = [setting('unrelated', 'HKCR'), setting('child', r'HKU\S-1-5-21\Software\Classes')]
        self.assertEqual(fixture_evidence(attempt, rows, {'child'})[0], 'namespace-mismatch')
        self.assertIsNone(fixture_evidence(attempt, [setting('child', 'HKCR')], {'child'})[0])

    def test_module_identity_requires_the_copied_bytes_and_rule_import_hash(self):
        attempt = dict(case_id='component_image', module_sha256='ca' * 32)
        def loaded(digest, imphash):
            return dict(event_id=7, fields=dict(ProcessGuid='actor', ImageLoaded=r'C:\lab\component-image-fixture.dll',
                                                Hashes=f'SHA256={digest},IMPHASH={imphash}'))
        good = sorted(COMPONENT_IMPHASHES)[0]
        for digest, imphash, expected in [
            ('bb' * 32, good, 'prerequisite-unverified'),
            (attempt['module_sha256'], 'de' * 16, 'prerequisite-unmet'),
            (attempt['module_sha256'], good, None),
        ]:
            with self.subTest(expected=expected):
                self.assertEqual(fixture_evidence(attempt, [loaded(digest, imphash)], {'actor'})[0], expected)
