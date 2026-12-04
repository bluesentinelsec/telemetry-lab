import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "network_blocks", ROOT / "lab-environment/scripts/network_blocks.py"
)
network = importlib.util.module_from_spec(spec)
spec.loader.exec_module(network)


class NetworkBlocks(unittest.TestCase):
    def test_repetition_ids_are_complete_disjoint_and_bounded(self):
        for requested in [1, 19, 20, 21, 47, 200]:
            with self.subTest(requested=requested):
                plan = network.blocks(requested)
                self.assertEqual(
                    [i for start, finish in plan for i in range(start, finish + 1)],
                    list(range(1, requested + 1)),
                )
                self.assertTrue(all(finish - start < 20 for start, finish in plan))
        with self.assertRaises(ValueError):
            network.blocks(0)

    def test_only_repetition_metadata_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            src, dest = folder / "source.zip", folder / "block.zip"
            with ZipFile(src, "w") as z:
                z.writestr("cases.json", json.dumps(sorted(network.CASES)))
                z.writestr("builds/ucrt/fixture", b"test-fixture")
                z.writestr("repetitions.json", '{"count":200}')
            network.prepare(src, dest, 21, 40)
            with ZipFile(src) as before, ZipFile(dest) as after:
                self.assertEqual(before.namelist(), after.namelist())
                for member in ["cases.json", "builds/ucrt/fixture"]:
                    self.assertEqual(before.read(member), after.read(member))
                self.assertEqual(
                    json.loads(after.read("repetitions.json")),
                    {"first": 21, "count": 20},
                )
            with self.assertRaises(FileExistsError):
                network.prepare(src, dest, 21, 40)

    def test_rejects_a_payload_from_a_different_profile(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            with ZipFile(folder / "other.zip", "w") as z:
                z.writestr("cases.json", '["different-case"]')
            with self.assertRaisesRegex(ValueError, "three local network"):
                network.prepare(folder / "other.zip", folder / "block.zip", 1, 20)
            self.assertFalse((folder / "block.zip").exists())
