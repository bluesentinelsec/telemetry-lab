import hashlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


HARNESS = Path(__file__).resolve().parent
script = HARNESS.parents[2] / 'lab-environment/scripts/package-driver93.py'
spec = importlib.util.spec_from_file_location('qualification_packager', script)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


class ComponentPackageTest(unittest.TestCase):
    def test_clean_and_offline_assembly_check_the_same_bytes(self):
        data = b'component fixture verification'
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / 'comsvcs.dll'
            image.write_bytes(data)
            with patch.object(packager, 'COMPONENT_SHA256', hashlib.sha256(data).hexdigest()):
                with patch.object(packager, 'urlopen', return_value=io.BytesIO(data)) as fetch:
                    self.assertEqual(packager.component_bytes(image), data)
                    fetch.assert_not_called()
                    self.assertEqual(packager.component_bytes(), data)
                    fetch.assert_called_once_with(packager.COMPONENT_URL, timeout=60)
                image.write_bytes(data + b'x')
                with self.assertRaisesRegex(ValueError, 'qualified Windows'):
                    packager.component_bytes(image)
                with patch.object(packager, 'urlopen', return_value=io.BytesIO(b'bad')):
                    with self.assertRaises(ValueError):
                        packager.component_bytes()

    def test_deployment_checks_the_qualified_component_digest(self):
        self.assertIn(packager.COMPONENT_SHA256, (HARNESS / 'qualify_lab.ps1').read_text())
