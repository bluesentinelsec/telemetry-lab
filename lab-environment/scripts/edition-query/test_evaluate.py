import csv
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from evaluate import CHANNEL, MODULE, NS, RULE, evaluate


class QueryEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.records = ET.Element("records")
        receipt = dict(pid=30, image="dism.exe", sha256="09", exit_code=0, query="/Get-CurrentEdition")
        (self.directory / "active-process.json").write_text(json.dumps(receipt))
        self.event(1, 100, ProcessId="30", Image="dism.exe", ProcessGuid="root", ParentProcessGuid="launcher",
                   CommandLine="dism.exe /online /Get-CurrentEdition", Hashes="SHA256=09")
        self.event(1, 101, ProcessId="31", Image="worker.exe", ProcessGuid="worker", ParentProcessGuid="root",
                   CommandLine="worker.exe", Hashes="SHA256=11")

    def event(self, eid, record, **fields):
        event = ET.SubElement(self.records, NS+"Event")
        system = ET.SubElement(event, NS+"System")
        ET.SubElement(system, NS+"Provider", Name="Microsoft-Windows-Sysmon")
        for key,value in (("Channel", CHANNEL), ("EventID", eid), ("EventRecordID", record)):
            ET.SubElement(system, NS+key).text = str(value)
        data = ET.SubElement(event, NS+"EventData")
        for name,value in fields.items():
            ET.SubElement(data, NS+"Data", Name=name).text = value

    def run_check(self, alerts):
        ET.ElementTree(self.records).write(self.directory / "active.xml", encoding="utf-8")
        with (self.directory / "active-alerts.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("RuleID", "RecordID"))
            writer.writerows((RULE, n) for n in alerts)
        return evaluate(self.directory, "active")

    def test_child_trace_and_same_record_alert_are_required(self):
        self.event(7, 102, ImageLoaded=MODULE, ProcessGuid="root")
        self.event(10, 103, CallTrace="ntdll.dll", SourceProcessGUID="root")
        self.event(10, 104, CallTrace=MODULE.upper(), SourceProcessGUID="worker")
        self.event(10, 105, CallTrace=MODULE, SourceProcessGUID="unrelated")
        result = self.run_check([104,105])
        self.assertEqual(result["attributable_alerts"], [104])
        self.assertEqual(result["tree_event10"], 2)
        with self.assertRaisesRegex(ValueError, "record IDs disagree"):
            self.run_check([102,105])
