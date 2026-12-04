import hashlib
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET


class ExecutableCreationProfileTest(unittest.TestCase):
    def test_default_amendment_adds_only_workspace_executable_detection(self):
        harness = Path(__file__).resolve().parent
        config = harness.parents[2] / "lab-environment/config"
        previous = ET.parse(config / "sysmon-pre-event29.xml").getroot()
        profile = (config / "sysmon.xml").read_bytes().replace(b"\r\n", b"\n")
        self.assertIn(hashlib.sha256(profile).hexdigest(),
                      (harness / "qualification-profile.ps1").read_text())
        current = ET.fromstring(profile)
        filters = current.find("EventFiltering")
        detection, = filters.findall("FileExecutableDetected")
        self.assertEqual(detection.attrib, {"onmatch": "include"})
        destination, = list(detection)
        self.assertEqual((destination.tag, destination.attrib, destination.text),
                         ("TargetFilename", {"condition": "begin with"}, r"C:\Temp\TelemetryLab-"))
        filters.remove(detection)
        for doc in (previous, current):
            ET.indent(doc)
        self.assertEqual(ET.tostring(current), ET.tostring(previous))
