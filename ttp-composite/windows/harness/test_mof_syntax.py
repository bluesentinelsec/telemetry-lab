import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from run_native import check_child


class MofSyntaxTest(unittest.TestCase):
    def test_each_mode_owns_a_unique_fixture_in_windows_temp(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            system = work / "Windows"
            temp = system / "Temp"
            temp.mkdir(parents=True)
            program = work / "mof_syntax.exe"
            paths = []

            def execute(actual_program, mode, case, source, target, cwd, receipt):
                self.assertEqual((actual_program, case, cwd), (program, "mof_syntax", work))
                self.assertEqual(source.parent.parent, temp)
                self.assertEqual(source.name, "fixture.mof")
                self.assertEqual(source.read_text(), "class TelemetryLabSyntaxFixture { string Label; };")
                self.assertEqual(receipt["fixture_path"], str(source))
                paths.append(source)
                receipt["stdout"] = "successfully parsed" if mode == "active" else ""

            with patch.dict(os.environ, SystemRoot=str(system)), patch("run_native.execute", execute):
                for mode in ("control", "active"):
                    check_child("mof_syntax", mode, program, work, {})
                    self.assertEqual(list(temp.iterdir()), [])
            self.assertEqual(len(set(paths)), 2)
