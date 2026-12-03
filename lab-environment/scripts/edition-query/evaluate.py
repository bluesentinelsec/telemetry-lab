"""Evaluate a DISM pair using its EVTX projection and the stock detector CSV."""
import csv
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

RULE = "802d822e-40ea-c4d1-273d-32cc37aa88cb"
MODULE = "editionupgrademanagerobj.dll"
NS = "{http://schemas.microsoft.com/win/2004/08/events/event}"
CHANNEL = "Microsoft-Windows-Sysmon/Operational"


def evaluate(directory, mode):
    proc = json.loads((directory / f"{mode}-process.json").read_text(encoding="utf-8-sig"))
    if proc["exit_code"] != 0:
        raise ValueError(f"{mode} DISM command failed")
    events = []
    for node in ET.parse(directory / f"{mode}.xml").getroot():
        system = node.find(NS + "System")
        if system.findtext(NS + "Channel") != CHANNEL or system.find(NS+"Provider").get("Name") != "Microsoft-Windows-Sysmon":
            raise ValueError("Unexpected event source")
        fields = {e.get("Name"): e.text or "" for e in node.findall(f"{NS}EventData/{NS}Data")}
        events.append(dict(fields, eid=int(system.findtext(NS+"EventID")), record=int(system.findtext(NS+"EventRecordID"))))
    starts = sorted((e for e in events if e["eid"] == 1), key=lambda e:e["record"])
    root, = [e for e in starts if e["ProcessId"] == str(proc["pid"]) and e["Image"].lower() == proc["image"].lower()
             and "SHA256="+proc["sha256"].upper() in e["Hashes"].upper().split(",")
             and proc["query"].lower() in e["CommandLine"].lower().split()]
    owners = {root["ProcessGuid"].lower()}
    for e in starts:
        if e["ParentProcessGuid"].lower() in owners:
            owners.add(e["ProcessGuid"].lower())
    access = [e for e in events if e["eid"] == 10]
    matched = {e["record"] for e in access if MODULE in e["CallTrace"].lower()}
    owned = {e["record"] for e in access if e["SourceProcessGUID"].lower() in owners}
    with (directory / f"{mode}-alerts.csv").open(encoding="utf-8-sig", newline="") as stream:
        alerts = {int(r["RecordID"]) for r in csv.DictReader(stream) if r["RuleID"].lower() == RULE}
    if alerts != matched:
        raise ValueError(f"{mode} raw and detector record IDs disagree: {matched}, {alerts}")
    return dict(mode=mode, root_record=root["record"], command=root["CommandLine"], tree_processes=len(owners),
                event10_total=len(access), tree_event10=len(owned), raw_matches=sorted(matched),
                selected_alerts=sorted(alerts), attributable_alerts=sorted(owned & alerts))


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    control, active = [evaluate(directory, m) for m in ("control","active")]
    qualifies = bool(active["attributable_alerts"]) and not control["selected_alerts"]
    result = dict(pilot_qualified=qualifies, control=control, active=active)
    (directory / "verdict.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
