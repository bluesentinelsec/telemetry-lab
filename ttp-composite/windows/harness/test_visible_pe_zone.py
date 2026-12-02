import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from run_native import check_file


class VisibleExecutableZoneTest(unittest.TestCase):
    def test_zone_readback_and_carrier_integrity_are_both_required(self):
        for mode, alteration, valid in (
            ('active', None, True), ('control', None, True),
            ('active', 'carrier', False), ('active', 'stream', False),
        ):
            with self.subTest(mode=mode, alteration=alteration), tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
                root = Path(tmp)
                system = root / 'System32'
                system.mkdir()
                (system / 'hostname.exe').write_bytes(b'visible fixture bytes')
                stack.enter_context(patch.dict('os.environ', {'SystemRoot': str(root)}))
                def execute(program, action, case, source, target, work, receipt):
                    if action == 'active':
                        (work / 'carrier.exe:Zone.Identifier').write_bytes(
                            b'wrong' if alteration == 'stream' else b'[ZoneTransfer]\r\nZoneId=3\r\n')
                    if alteration == 'carrier':
                        (work / 'carrier.exe').write_bytes(b'changed')
                stack.enter_context(patch("run_native.execute", execute))
                receipt = {}
                if valid:
                    check_file('visible_pe_zone', mode, None, stack, root, receipt)
                    self.assertEqual(receipt['carrier_sha256'], receipt['after_carrier_sha256'])
                else:
                    with self.assertRaisesRegex(ValueError, 'carrier bytes or zone marker'):
                        check_file('visible_pe_zone', mode, None, stack, root, receipt)
