import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lab-environment/scripts"))
from single_host_campaign import pack, verify, RUNTIMES


class SingleHostTests(unittest.TestCase):
    def test_single_payload_has_same_membership_at_one_and_200_repetitions(self):
        for count in [1, 200]:
            with TemporaryDirectory() as tmp:
                root = Path(tmp)
                profiles = []
                for name in ["standard", "network", "blocking", "local", "version"]:
                    (root/(name + ".zip")).write_bytes(name.encode())
                    profiles.append(dict(profile=name, cases=[name], payload_sha256=name))
                with ZipFile(pack(root, profiles, count)) as asset:
                    manifest = json.loads(asset.read("campaign.json"))
                    self.assertEqual(6, len(asset.namelist()))
                    self.assertEqual(RUNTIMES, manifest["runtimes"])
                    self.assertEqual(count, manifest["repetitions"])
                    self.assertEqual(20, manifest["block_size"])
                    self.assertEqual([p["profile"] for p in profiles], [p["name"] for p in manifest["profiles"]])

    def test_quota_and_host_identity_both_required(self):
        receipt = dict(account_sid="S-1-5-18", instance="i-primary", phase="version", generation=1, planned=16, accepted=16, complete=True)
        verify(receipt, "version", "i-primary", 1, 16)
        for change in [dict(instance="i-secondary"), dict(phase="admin"), dict(generation=2),
                       dict(account_sid="S-1-5-21-1-2-3-500"), dict(planned=15), dict(accepted=15), dict(complete=False)]:
            with self.assertRaises(RuntimeError):
                verify(dict(receipt, **change), "version", "i-primary", 1, 16)

    def test_administrator_phase_requires_local_administrator_identity(self):
        summary = dict(instance="i-single", phase="admin", generation=1, planned=2, accepted=2, complete=True,
                       account_sid="S-1-5-21-1-2-3-500")
        verify(summary, "admin", "i-single", 1, 2)
        with self.assertRaises(RuntimeError):
            verify(dict(summary, account_sid="S-1-5-18"), "admin", "i-single", 1, 2)
