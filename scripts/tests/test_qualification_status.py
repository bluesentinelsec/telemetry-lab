import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lab-environment/scripts"))
from qualification_status import wait_for_partitions


class QualificationStatusTests(unittest.TestCase):
    @patch("qualification_status.subprocess.check_output")
    def test_attempted_quota_without_accepted_quota_is_incomplete(self, call):
        for status, accepted, complete in [("completed", 399, False), ("failed", 400, False), ("completed", 400, True)]:
            call.side_effect = [b'["native-qualification/ucrt/measurement-status.json"]',
                                json.dumps(dict(status=status, accepted=accepted, partition="ucrt")).encode()]
            if complete:
                wait_for_partitions("bucket", "region", {"ucrt": 400})
            else:
                with self.assertRaises(RuntimeError):
                    wait_for_partitions("bucket", "region", {"ucrt": 400})
