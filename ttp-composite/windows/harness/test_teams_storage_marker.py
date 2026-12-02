import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from run_native import check_child


class TeamsMarkerTest(unittest.TestCase):
    def test_active_requires_matching_readback_and_control_requires_silence(self):
        for mode, result in [('active', 'read'), ('active', 'wrong'), ('control', ''), ('control', 'read')]:
            with self.subTest(mode=mode, result=result), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                receipt = {}

                def measured(program, actual_mode, operation, source, target, cwd, row):
                    self.assertEqual((source, target), ('unused', 'unused'))
                    self.assertEqual(actual_mode, mode)
                    marker = cwd / 'fixture' / 'Microsoft' / 'Teams' / 'Local Storage' / 'leveldb' / 'telemetry-marker.txt'
                    row['stdout'] = marker.read_text() if result == 'read' else result

                with patch('run_native.execute', side_effect=measured):
                    if (mode, result) in [('active', 'wrong'), ('control', 'read')]:
                        with self.assertRaisesRegex(ValueError, 'readback'):
                            check_child('teams_storage_marker', mode, work / 'fixture.exe', work, receipt)
                    else:
                        check_child('teams_storage_marker', mode, work / 'fixture.exe', work, receipt)
