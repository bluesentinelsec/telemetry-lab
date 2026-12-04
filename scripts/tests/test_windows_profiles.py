import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("windows_release", ROOT / "lab-environment/scripts/windows-release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class WindowsProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.coverage = self.root / "ttp-composite/coverage"
        self.coverage.mkdir(parents=True)
        selection = ROOT / "ttp-composite/windows/harness/selection.json"
        self.catalog = json.loads(selection.read_text())
        (self.coverage / "selection.json").write_text(selection.read_text())
        roster = ROOT / "docs/windows-rule-selection/amendment-04/implementation-roster.csv"
        (self.coverage / "implementation-roster.csv").write_bytes(roster.read_bytes())
        names = [row["case_id"] for row in self.catalog["candidates"]]
        (self.root / "manifest.json").write_text(json.dumps({"os": "windows", "composites": names}))

    def test_amendment_is_partitioned_exactly_once(self):
        groups = release.profiles(self.root)
        self.assertEqual({k: len(v) for k, v in groups.items()},
                         dict(standard=50, network=3, version=1, blocking=1, local=1))
        combined = [name for cases in groups.values() for name in cases]
        self.assertCountEqual(combined, [c["case_id"] for c in self.catalog["candidates"]])
        self.assertEqual(tuple(groups["blocking"]), ("blocked_executable",))
        self.assertEqual(tuple(groups["local"]), ("local_image_query",))
        self.assertNotIn("blocked_marker", combined)

    def test_standard_volume_budgets_using_uncompressed_largest_build_and_all_capture_attempts(self):
        payload = self.root / "standard.zip"
        with ZipFile(payload, "w", compression=ZIP_DEFLATED) as archive:
            for number in range(8):
                archive.writestr(f"builds/windows-{number}/coverage/program.exe", bytes(65536 if number == 7 else 1))
                archive.writestr(f"builds/windows-{number}/coverage/runtime.dll", bytes(65536 if number == 7 else 1))
            archive.writestr("detector.zip", bytes(262144))
        # Four captures x 2048 repetitions x 128 KiB should require one whole GiB.
        storage = release.standard_disk_plan(payload, 2048)
        self.assertEqual(storage["largest_build"], "windows-7")
        self.assertEqual(storage["stage_bytes_by_build"]["windows-7"], 131072)
        self.assertEqual(storage["volume_gib"], 151)
        self.assertEqual(release.standard_disk_plan(payload, 2049)["volume_gib"], 152)

    def test_swapping_in_a_retired_rule_fails_even_at_the_same_count(self):
        self.catalog["candidates"][0]["rule_id"] = "retired"
        (self.coverage / "selection.json").write_text(json.dumps(self.catalog))
        with self.assertRaisesRegex(ValueError, "amended 56-case roster"):
            release.profiles(self.root)
