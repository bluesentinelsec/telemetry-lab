"""Verify the prevention comparison against original Sysmon records (requires evtx)."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from evtx import PyEvtxParser

NS = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}
VENDOR = "A371980F5893F4ECF3B06B6CDE388DC9C6AC2D311B7B5708D61EAFA84C5C0B41"


RULE = "68f30671-6137-9dd2-97aa-cc8958cbd7cc"


def target_alerts(path):
    with path.open(encoding="utf-8-sig") as stream:
        return {int(row["RecordID"]) for row in csv.DictReader(stream) if row["RuleID"].lower() == RULE}


def audit(directory):
    if (directory / "status.txt").read_text() != "completed":
        raise ValueError("Collector did not finish")
    events = []
    for record in PyEvtxParser(str(directory / "sysmon.evtx")).records():
        node = ET.fromstring(record["data"])
        channel = node.findtext("e:System/e:Channel", namespaces=NS)
        if channel != "Microsoft-Windows-Sysmon/Operational":
            raise ValueError(f"Unexpected channel {channel}")
        event_id = int(node.findtext("e:System/e:EventID", namespaces=NS))
        number = int(node.findtext("e:System/e:EventRecordID", namespaces=NS))
        fields = {item.attrib["Name"]: item.text or "" for item in node.findall("e:EventData/e:Data", NS)}
        events.append((event_id, number, fields))
    alerts = target_alerts(directory / "lab-alerts.csv")
    published = target_alerts(directory / "published-alerts.csv")
    rows = []
    for trial in ["A1-marker", "B-reference", "A2-marker"]:
        receipt = json.loads((directory / (trial + ".json")).read_text(encoding="utf-8-sig"))
        digest = hashlib.sha256((directory / (trial + ".xml")).read_bytes()).hexdigest()
        if receipt["policy_sha256"].lower() != digest:
            raise ValueError(f"{trial} policy digest mismatch")
        starts = [(r, f) for eid, r, f in events if eid == 1 and f["ProcessId"] == str(receipt["vendor_pid"])
                  and f["Image"].lower().endswith("\\sdelete64.exe") and "SHA256=" + VENDOR in f["Hashes"].upper().split(",")]
        if len(starts) != 1:
            raise ValueError(f"{trial} had {len(starts)} matching vendor starts")
        start, vendor = starts[0]
        qualified = [r for eid, r, f in events if eid == 28 and f["ProcessGuid"] == vendor["ProcessGuid"]
                     and f["TargetFilename"].casefold() == receipt["marker"].casefold()]
        rows.append(dict(trial=trial, vendor_start=start, vendor_exit=receipt["vendor_exit"],
                         marker_before=receipt["before"], marker_after=receipt["after"],
                         ordinary_removed=receipt["ordinary_removed"], pe_exists=receipt["pe_exists"],
                         pe_copy_error=receipt["pe_copy_error"], pe_block_records=[r for eid, r, f in events
                         if eid == 27 and f["TargetFilename"].casefold() == receipt["pe"].casefold()],
                         vendor_block_records=qualified, matching_alerts=sorted(set(qualified) & alerts),
                         vendor_deletion_records=[r for eid, r, f in events if eid in (23, 26) and
                         f["ProcessGuid"] == vendor["ProcessGuid"]]))
    return dict(evidence_sha256=hashlib.sha256((directory / "evidence.zip").read_bytes()).hexdigest(),
                published_alert_records=sorted(published), lab_alert_records=sorted(alerts),
                records=len(events), all_block_records=[r for eid, r, _ in events if eid == 28], trials=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    print(json.dumps(audit(parser.parse_args().evidence), indent=2))
