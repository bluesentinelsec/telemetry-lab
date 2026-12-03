"""Inspect one recovery pilot's original EVTX and Hayabusa output (pip package evtx)."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from evtx import PyEvtxParser

NAMESPACE = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}
RULE = "43e75355-271c-2069-4eca-cc2e117f8510"


def audit(root):
    with (root / "alerts.csv").open(encoding="utf-8-sig") as stream:
        alerts = {row["RecordID"] for row in csv.DictReader(stream) if row["RuleID"].lower() == RULE}
    events = []
    for record in PyEvtxParser(str(root / "events.evtx")).records():
        event = ET.fromstring(record["data"])
        event_id = int(event.findtext("e:System/e:EventID", namespaces=NAMESPACE))
        if event_id not in (1, 5, 8):
            continue
        number = event.findtext("e:System/e:EventRecordID", namespaces=NAMESPACE)
        fields = {item.attrib["Name"]: item.text or "" for item in event.findall("e:EventData/e:Data", NAMESPACE)}
        events.append((event_id, number, fields))

    raw_digest = (root / "editor-sha256.txt").read_bytes()
    encoding = "utf-16" if raw_digest.startswith(b"\xff\xfe") else "utf-8-sig"
    digest = raw_digest.decode(encoding).strip().upper()
    results = []
    for mode in ("close", "recover"):
        work = root / mode
        r = json.loads((work / "launch.json").read_text(encoding="utf-8-sig"))
        child_pid = str(r["child"])
        starts = [(n, f) for eid, n, f in events if eid == 1 and f["ProcessId"] == child_pid
                  and f["ParentProcessId"] == str(r["parent"]) and f["Image"].lower() == r["image"].lower()
                  and "SHA256=" + digest in f["Hashes"].upper().split(",")]
        if len(starts) != 1:
            raise ValueError(f"{mode} has {len(starts)} matching child starts")
        start, child = starts[0]
        registration = (work / "ready.txt").read_text().strip()
        if registration != f"{child_pid} registered":
            raise ValueError(f"{mode} registration differs from child identity")
        records = []
        for eid, number, fields in events:
            if eid == 8 and fields["TargetProcessGuid"] == child["ProcessGuid"]:
                if fields["TargetImage"].lower() != child["Image"].lower() or fields["TargetProcessId"] != child_pid:
                    raise ValueError(f"Conflicting target identity on record {number}")
                records.append(dict(record=number, source=fields["SourceImage"], function=fields["StartFunction"],
                                    utc=fields["UtcTime"], selected_alert=number in alerts))
        marker = work / "document.txt"
        results.append(dict(mode=mode, child_pid=child_pid, start_record=start, finished=r["finished"],
                            exit_code=r["exit_code"], marker=marker.read_text().strip() if marker.exists() else None,
                            expected_marker=f"{child_pid} " + ("closed" if mode == "close" else "recovered"),
                            thread_records=records))
    return {"evidence_sha256": hashlib.sha256((root / "evidence.zip").read_bytes()).hexdigest(),
            "rule_id": RULE, "observations": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    print(json.dumps(audit(parser.parse_args().evidence), indent=2))
