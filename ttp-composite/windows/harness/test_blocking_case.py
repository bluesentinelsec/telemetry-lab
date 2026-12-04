from copy import deepcopy
from pathlib import Path
import hashlib
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

from analyze import blocking_records
from blocking_case import PROFILE_SHA256


class BlockingCaseTest(unittest.TestCase):
    def test_profile_adds_only_the_exact_marker_filter(self):
        config = Path(__file__).resolve().parents[3] / "lab-environment/config"
        original = ET.fromstring((config / "sysmon-pre-event29.xml").read_bytes())
        data = (config / "sysmon-blocking-marker.xml").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(data).hexdigest(), PROFILE_SHA256)
        candidate = ET.fromstring(data)
        rules = candidate.find("EventFiltering")
        extra, = rules.findall("FileBlockShredding")
        self.assertEqual(extra.attrib, {"onmatch": "include"})
        target, = list(extra)
        self.assertEqual((target.tag, target.attrib, target.text),
                         ("TargetFilename", {"condition": "is"}, r"C:\lab\blocking-probe\marker.txt"))
        rules.remove(extra)
        for doc in (original, candidate):
            ET.indent(doc)
        self.assertEqual(ET.tostring(original), ET.tostring(candidate))

    def test_packager_requires_a_dedicated_case_and_vendor_archive(self):
        script = Path(__file__).resolve().parents[3] / "lab-environment/scripts/package-driver93.py"
        required = [sys.executable, str(script), "--builds", ".", "--output", "unused.zip",
                    "--python", "unused.zip", "--detector", "unused.zip", "--sysmon", "unused.zip"]
        for extra, reason in [
                (["--case", "blocked_marker"], "Supply --sdelete-archive"),
                (["--case", "driver_temp", "--sdelete-archive", "unused.zip"], "Supply --sdelete-archive"),
                (["--case", "driver_temp", "--case", "blocked_marker"], "dedicated qualification")]:
            with self.subTest(extra=extra):
                result = subprocess.run(required + extra, text=True, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn(reason, result.stderr)

    def test_target_record_requires_vendor_hash_lineage_and_file(self):
        attempt = dict(fixture_actor="vendor", fixture_sha256="abcd", marker_path="marker")
        start = dict(event_id=1, fields=dict(ParentProcessGuid="parent", Image="Vendor", ProcessGuid="child",
                                           Hashes="SHA256=ABCD"))
        block = dict(event_id=28, record_id=13, fields=dict(ProcessGuid="child", Image="vendor", TargetFilename="marker"))
        self.assertEqual(({"child"}, {"13"}), blocking_records(attempt, [start, block], "parent"))
        for obj, field, value in [(start, "Hashes", "SHA256=CDEF"), (start, "ParentProcessGuid", "other"),
                                  (block, "TargetFilename", "other"), (block, "ProcessGuid", "other")]:
            changed = deepcopy(obj)
            changed["fields"][field] = value
            events = [changed if e is obj else e for e in [start, block]]
            with self.subTest(field=field):
                self.assertEqual(set(), blocking_records(attempt, events, "parent")[1])
